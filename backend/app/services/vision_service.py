from __future__ import annotations

import logging
import statistics
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import ImageEnhance, ImageFilter, ImageOps, ImageStat

logger = logging.getLogger(__name__)

try:
    from doctr.io import DocumentFile
    from doctr.models import ocr_predictor
except Exception:  # pragma: no cover - optional dependency safety
    DocumentFile = None
    ocr_predictor = None

from .image_processor import ProcessedImage


@dataclass(slots=True)
class VisionResult:
    text: str
    content_type: str
    visual_description: str | None
    confidence: float


class VisionService:
    def __init__(
        self,
        ocr_language: str = "eng",
        det_arch: str = "db_resnet50",
        reco_arch: str = "crnn_vgg16_bn",
        assume_straight_pages: bool = True,
        detect_orientation: bool = False,
    ) -> None:
        self.ocr_language = ocr_language
        self.det_arch = det_arch
        self.reco_arch = reco_arch
        self.assume_straight_pages = assume_straight_pages
        self.detect_orientation = detect_orientation
        self._predictor = None

    def _ensure_predictor(self):
        if self._predictor is not None:
            return self._predictor
        if DocumentFile is None or ocr_predictor is None:
            raise RuntimeError("docTR is not available.")
        self._predictor = ocr_predictor(
            det_arch=self.det_arch,
            reco_arch=self.reco_arch,
            pretrained=True,
            assume_straight_pages=self.assume_straight_pages,
            detect_orientation=self.detect_orientation,
            preserve_aspect_ratio=True,
            symmetric_pad=True,
        )
        return self._predictor

    def _preprocess(self, image):
        """Sharpen and boost contrast so docTR can read low-quality images."""
        image = ImageOps.autocontrast(image, cutoff=2)
        image = ImageEnhance.Sharpness(image).enhance(2.0)
        image = ImageEnhance.Contrast(image).enhance(1.5)
        return image

    def analyze(self, processed: ProcessedImage) -> VisionResult:
        try:
            predictor = self._ensure_predictor()
            img = self._preprocess(processed.image)
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp_path = tmp.name
                img.save(tmp_path, format="PNG")
            doc = DocumentFile.from_images(tmp_path)
            result = predictor(doc)
            export = result.export()
            logger.debug("docTR export: %s", export)

            text, confidences = self._extract_text(export)
            logger.info("OCR extracted text=%r confidences=%s", text, confidences)
            confidence = self._compute_confidence(confidences, text)
        except Exception:
            logger.exception("docTR OCR failed")
            text = ""
            confidence = 0.2

        content_type = self._classify(text, confidence)
        visual_description = self._describe(processed, text, content_type, confidence)

        return VisionResult(
            text=text,
            content_type=content_type,
            visual_description=visual_description,
            confidence=confidence,
        )

    def _compute_confidence(self, confidences: list[float], text: str) -> float:
        if confidences:
            score = statistics.fmean(confidences) / 100.0
        else:
            score = 0.0
        if text:
            # Any non-empty OCR result gets at least 0.5 confidence
            score = max(score, min(0.95, 0.5 + min(len(text), 200) / 400.0))
        return round(min(score, 0.99), 2)

    def _classify(self, text: str, confidence: float) -> str:
        lower = text.lower().strip()
        if not lower:
            return "image"
        if "?" in lower or lower.startswith(
            (
                "what ",
                "what's ",
                "why ",
                "how ",
                "when ",
                "where ",
                "who ",
                "which ",
                "is ",
                "are ",
                "can ",
                "could ",
                "should ",
                "would ",
            )
        ):
            return "question"
        if any(token in lower for token in ("summarize", "summarise", "summary")):
            return "paragraph"
        if confidence < 0.35:
            return "image"
        if len(lower.split()) >= 20 or len(lower) >= 120:
            return "paragraph"
        return "text"

    def _describe(
        self,
        processed: ProcessedImage,
        text: str,
        content_type: str,
        confidence: float,
    ) -> str | None:
        if content_type == "image":
            stat = ImageStat.Stat(processed.image)
            contrast = sum(stat.stddev) / max(len(stat.stddev), 1)
            if contrast < 10:
                return "A low-detail image with no readable text detected."
            return "A visual scene or image without readable text."

        if content_type == "question":
            return "An image containing a readable question."
        if content_type == "paragraph":
            return "An image containing a readable paragraph or block of text."
        if content_type == "text":
            return "An image containing readable text."
        return None

    def _fallback_description(self, processed: ProcessedImage) -> str:
        return f"An image of size {processed.width} by {processed.height} pixels."

    def _normalize_text(self, text: str) -> str:
        return " ".join(text.split()).strip()

    def _extract_text(self, exported: dict) -> tuple[str, list[float]]:
        words: list[str] = []
        confidences: list[float] = []

        for page in exported.get("pages", []):
            for block in page.get("blocks", []):
                for line in block.get("lines", []):
                    line_words: list[str] = []
                    for word in line.get("words", []):
                        value = (word.get("value") or "").strip()
                        if not value:
                            continue
                        line_words.append(value)
                        try:
                            confidences.append(float(word.get("confidence", 0.0)))
                        except (TypeError, ValueError):
                            continue
                    if line_words:
                        words.append(" ".join(line_words))

        return self._normalize_text(" ".join(words)), confidences
