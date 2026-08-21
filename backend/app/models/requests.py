from __future__ import annotations

from pydantic import BaseModel, Field


class CaptureMetadata(BaseModel):
    request_id: str | None = Field(default=None)
    device_id: str | None = Field(default=None)


class ContentResponse(BaseModel):
    text: str
    type: str
    confidence: float
    visual_description: str | None = None


class IntentResponse(BaseModel):
    type: str
    confidence: float


class AudioResponse(BaseModel):
    format: str
    path: str
    url: str | None = None


class TimingResponse(BaseModel):
    total_ms: int
    image_processing_ms: int | None = None
    vision_ms: int | None = None
    intent_ms: int | None = None
    llm_ms: int | None = None
    normalization_ms: int | None = None
    tts_ms: int | None = None
    audio_delivery_ms: int | None = None


class CaptureSuccessResponse(BaseModel):
    request_id: str
    status: str
    device_id: str | None = None
    content: ContentResponse
    intent: IntentResponse
    answer: str
    audio: AudioResponse
    timing: TimingResponse


class ErrorDetail(BaseModel):
    code: str
    message: str


class CaptureErrorResponse(BaseModel):
    request_id: str
    status: str
    error: ErrorDetail

