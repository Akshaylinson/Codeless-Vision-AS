from __future__ import annotations

import logging
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from ..core.config import Settings

logger = logging.getLogger(__name__)

try:
    from pocket_tts import TTSModel
except Exception:  # pragma: no cover - optional dependency safety
    TTSModel = None


@dataclass(slots=True)
class TTSResult:
    path: str
    format: str
    provider: str


class TTSProvider(Protocol):
    def synthesize(self, text: str, output_path: Path) -> None: ...


class PocketTTSProvider:
    def __init__(self, settings: Settings) -> None:
        if TTSModel is None:
            raise RuntimeError("pocket-tts is not installed.")
        self.settings = settings
        self._model = None
        self._voice_state = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        language = self.settings.tts_language.strip() or "english"
        self._model = TTSModel.load_model(language=language)
        voice_prompt = self.settings.tts_voice_prompt.strip()
        prompt_path = Path(voice_prompt).expanduser()
        if voice_prompt and prompt_path.exists():
            self._voice_state = self._model.get_state_for_audio_prompt(str(prompt_path))
        else:
            self._voice_state = self._model.get_state_for_audio_prompt(voice_prompt or "alba")

    def synthesize(self, text: str, output_path: Path) -> None:
        self._ensure_loaded()
        assert self._model is not None
        assert self._voice_state is not None
        audio = self._model.generate_audio(self._voice_state, text)
        array = audio.detach().cpu().numpy()
        if array.ndim > 1:
            array = np.mean(array, axis=0)
        if array.dtype != np.int16:
            peak = float(np.max(np.abs(array))) or 1.0
            pcm = np.clip(array / peak, -1.0, 1.0)
            pcm = (pcm * 32767).astype(np.int16)
        else:
            pcm = array
        pcm = np.asarray(pcm, dtype=np.int16).reshape(-1)
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(int(self._model.sample_rate))
            wav_file.writeframes(pcm.tobytes())


class EspeakProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def synthesize(self, text: str, output_path: Path) -> None:
        voice = self.settings.tts_language.strip() or "en"
        command = [
            "espeak-ng",
            "-v",
            voice,
            "-w",
            str(output_path),
            text,
        ]
        subprocess.run(command, check=True, capture_output=True, text=True)


class TTSService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.provider_name = settings.tts_provider.lower().strip()
        self.provider = self._build_provider(self.provider_name)

    def _build_provider(self, provider_name: str) -> TTSProvider:
        if provider_name == "pocket_tts":
            try:
                return PocketTTSProvider(self.settings)
            except Exception as exc:
                if self.settings.tts_enable_fallback:
                    logger.warning("Pocket TTS unavailable, falling back to eSpeak: %s", exc)
                    return EspeakProvider(self.settings)
                raise
        if provider_name == "espeak":
            return EspeakProvider(self.settings)
        if self.settings.tts_enable_fallback:
            logger.warning("Unknown TTS provider '%s', falling back to eSpeak.", provider_name)
            return EspeakProvider(self.settings)
        raise RuntimeError(f"Unknown TTS provider: {provider_name}")

    def synthesize(self, text: str, output_path: Path) -> TTSResult:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.provider.synthesize(text, output_path)
        return TTSResult(path=str(output_path), format="wav", provider=self.provider_name)
