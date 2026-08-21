from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..core.config import get_settings

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class AudioSettings(BaseModel):
    playback_speed: float = Field(..., ge=0.25, le=4.0)


@router.get("")
def get_audio_settings() -> dict:
    return {"playback_speed": get_settings().audio_playback_speed}


@router.patch("")
def update_audio_settings(body: AudioSettings) -> dict:
    get_settings().audio_playback_speed = body.playback_speed
    return {"playback_speed": get_settings().audio_playback_speed}
