from __future__ import annotations

import logging
import time
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from ..core.config import get_settings
from ..models.requests import (
    AudioResponse,
    CaptureErrorResponse,
    CaptureSuccessResponse,
    ContentResponse,
    ErrorDetail,
    IntentResponse,
    TimingResponse,
)
from ..services.audio_service import AudioService
from ..services.image_processor import ImageProcessingError, ImageProcessor
from ..services.intent_service import IntentService
from ..services.kb_service import KBService
from ..services.llm_service import LLMService
from ..services.speech_service import TextNormalizer
from ..services.tts_service import TTSService
from ..services.vision_service import VisionService

router = APIRouter(prefix="/api/v1", tags=["capture"])

# Module-level singletons so cooldown state persists across requests
_llm_service: LLMService | None = None


def _get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService(get_settings())
    return _llm_service


@router.post(
    "/capture",
    response_model=CaptureSuccessResponse,
    responses={400: {"model": CaptureErrorResponse}, 422: {"model": CaptureErrorResponse}},
)
async def capture(
    request: Request,
    image: UploadFile = File(...),
    request_id: str | None = Form(default=None),
    device_id: str | None = Form(default=None),
    prompt: str | None = Form(default=None),
) -> CaptureSuccessResponse:
    settings = get_settings()
    pipeline_request_id = request_id or str(uuid.uuid4())
    started = time.perf_counter()
    timings: dict[str, int] = {}

    image_processor = ImageProcessor(
        max_upload_bytes=settings.max_upload_mb * 1024 * 1024,
        image_max_dimension=settings.image_max_dimension,
    )
    vision_service = VisionService(
        ocr_language=settings.ocr_language,
        det_arch=settings.doctr_det_arch,
        reco_arch=settings.doctr_reco_arch,
        assume_straight_pages=settings.doctr_assume_straight_pages,
        detect_orientation=settings.doctr_detect_orientation,
    )
    intent_service = IntentService()
    llm_service = _get_llm_service()
    kb_service = KBService(settings.kb_file_path)
    normalizer = TextNormalizer()
    tts_service = TTSService(settings)
    audio_service = AudioService(settings.audio_output_dir)

    try:
        image_started = time.perf_counter()
        image_bytes = await image.read()
        processed = image_processor.process(image_bytes=image_bytes, file_name=image.filename)
        timings["image_processing_ms"] = _elapsed_ms(image_started)

        use_vision_llm = settings.llm_provider.lower().strip() == "vision"

        if use_vision_llm:
            vision_text = ""
            vision_content_type = "image"
            vision_description = None
            vision_confidence = 1.0
            intent_type = "answer_question"
            intent_confidence = 1.0
        else:
            vision_started = time.perf_counter()
            vision = vision_service.analyze(processed)
            timings["vision_ms"] = _elapsed_ms(vision_started)

            intent_started = time.perf_counter()
            intent = intent_service.classify(
                text=vision.text,
                content_type=vision.content_type,
                visual_description=vision.visual_description,
            )
            timings["intent_ms"] = _elapsed_ms(intent_started)

            vision_text = vision.text
            vision_content_type = vision.content_type
            vision_description = vision.visual_description
            vision_confidence = vision.confidence
            intent_type = intent.intent
            intent_confidence = intent.confidence

        llm_started = time.perf_counter()
        llm_input: dict = {
            "user_prompt": (prompt or "").strip(),
        }
        if use_vision_llm:
            llm_input["image_bytes"] = image_bytes
            llm_input["mime_type"] = processed.mime_type
            kb_query = (prompt or "").strip()
        else:
            llm_input.update({
                "content_type": vision_content_type,
                "text": vision_text,
                "visual_description": vision_description,
                "intent": intent_type,
                "confidence": vision_confidence,
            })
            kb_query = vision_text

        kb_context = kb_service.build_context(kb_query)
        if kb_context:
            llm_input["kb_context"] = kb_context
            logger.info("KB context injected (%d chars)", len(kb_context))
        llm_result = llm_service.generate(llm_input)
        timings["llm_ms"] = _elapsed_ms(llm_started)

        speech_started = time.perf_counter()
        answer_for_tts = normalizer.normalize(llm_result.text)
        if not answer_for_tts:
            answer_for_tts = "I could not generate a spoken response."
        timings["normalization_ms"] = _elapsed_ms(speech_started)

        tts_started = time.perf_counter()
        audio_file_path = settings.audio_output_dir / f"{pipeline_request_id}.wav"
        tts_result = tts_service.synthesize(answer_for_tts, audio_file_path)
        timings["tts_ms"] = _elapsed_ms(tts_started)

        audio_delivery_started = time.perf_counter()
        audio_artifact = audio_service.build_artifact(Path(tts_result.path))
        timings["audio_delivery_ms"] = _elapsed_ms(audio_delivery_started)

        total_ms = _elapsed_ms(started)
        timings["total_ms"] = total_ms

        return CaptureSuccessResponse(
            request_id=pipeline_request_id,
            status="completed",
            device_id=device_id,
            content=ContentResponse(
                text=vision_text,
                type=vision_content_type,
                confidence=vision_confidence,
                visual_description=vision_description,
            ),
            intent=IntentResponse(
                type=intent_type,
                confidence=intent_confidence,
            ),
            answer=answer_for_tts,
            audio=AudioResponse(
                format=audio_artifact.format,
                path=audio_artifact.path,
                url=audio_artifact.url,
            ),
            timing=TimingResponse(**timings),
        )
    except ImageProcessingError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "request_id": pipeline_request_id,
                "status": "error",
                "error": {
                    "code": "IMAGE_INVALID",
                    "message": str(exc),
                },
            },
        )
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - defensive
        return JSONResponse(
            status_code=500,
            content={
                "request_id": pipeline_request_id,
                "status": "error",
                "error": {
                    "code": "PIPELINE_FAILED",
                    "message": "The capture pipeline failed unexpectedly.",
                },
            },
        )


@router.get("/audio/{file_name}")
def get_audio(file_name: str) -> FileResponse:
    settings = get_settings()
    audio_path = settings.audio_output_dir / file_name
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found.")
    return FileResponse(audio_path, media_type="audio/wav", filename=file_name)


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)
