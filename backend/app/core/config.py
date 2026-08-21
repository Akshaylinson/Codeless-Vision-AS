from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(slots=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Visual AI Companion")
    app_env: str = os.getenv("APP_ENV", "development")
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = _env_int("API_PORT", 8000)

    audio_output_dir: Path = Path(os.getenv("AUDIO_OUTPUT_DIR", "/app/audio"))
    logs_dir: Path = Path(os.getenv("LOGS_DIR", "/app/logs"))

    max_upload_mb: int = _env_int("MAX_UPLOAD_MB", 10)
    image_max_dimension: int = _env_int("IMAGE_MAX_DIMENSION", 1600)
    vision_confidence_threshold: float = _env_float("VISION_CONFIDENCE_THRESHOLD", 0.35)

    vision_provider: str = os.getenv("VISION_PROVIDER", "local_ocr")
    vision_base_url: str = os.getenv("VISION_BASE_URL", "")
    vision_api_key: str = os.getenv("VISION_API_KEY", "")
    vision_model: str = os.getenv("VISION_MODEL", "")
    ocr_language: str = os.getenv("OCR_LANGUAGE", "eng")
    doctr_det_arch: str = os.getenv("DOCTR_DET_ARCH", "db_resnet50")
    doctr_reco_arch: str = os.getenv("DOCTR_RECO_ARCH", "crnn_vgg16_bn")
    doctr_assume_straight_pages: bool = os.getenv("DOCTR_ASSUME_STRAIGHT_PAGES", "true").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    doctr_detect_orientation: bool = os.getenv("DOCTR_DETECT_ORIENTATION", "false").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    llm_provider: str = os.getenv("LLM_PROVIDER", "mock")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    llm_temperature: float = _env_float("LLM_TEMPERATURE", 0.2)
    llm_timeout_seconds: int = _env_int("LLM_TIMEOUT_SECONDS", 30)

    # Primary vision LLM (Google AI Studio or any OpenAI-compatible vision endpoint)
    primary_llm_base_url: str = os.getenv("PRIMARY_LLM_BASE_URL", "")
    primary_llm_api_key: str = os.getenv("PRIMARY_LLM_API_KEY", "")
    primary_llm_model: str = os.getenv("PRIMARY_LLM_MODEL", "gemini-2.0-flash")

    tts_provider: str = os.getenv("TTS_PROVIDER", "pocket_tts")
    tts_fallback_provider: str = os.getenv("TTS_FALLBACK_PROVIDER", "espeak")
    tts_model_id: str = os.getenv("TTS_MODEL_ID", "english")
    tts_language: str = os.getenv("TTS_LANGUAGE", "english")
    tts_voice_prompt: str = os.getenv(
        "TTS_VOICE_PROMPT",
        "alba",
    )
    tts_enable_fallback: bool = os.getenv("TTS_ENABLE_FALLBACK", "true").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    audio_playback_speed: float = _env_float("AUDIO_PLAYBACK_SPEED", 1.0)

    kb_file_path: Path = Path(os.getenv("KB_FILE_PATH", "/app/kb/knowledge_base.json"))

    def ensure_directories(self) -> None:
        self.audio_output_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.kb_file_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
