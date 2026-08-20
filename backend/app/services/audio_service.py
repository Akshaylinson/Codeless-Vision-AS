from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AudioArtifact:
    path: str
    format: str
    url: str


class AudioService:
    def __init__(self, audio_dir: Path, public_base: str = "/api/v1/audio") -> None:
        self.audio_dir = audio_dir
        self.public_base = public_base.rstrip("/")

    def build_artifact(self, file_path: Path) -> AudioArtifact:
        file_name = file_path.name
        return AudioArtifact(
            path=str(file_path),
            format="wav",
            url=f"{self.public_base}/{file_name}",
        )

