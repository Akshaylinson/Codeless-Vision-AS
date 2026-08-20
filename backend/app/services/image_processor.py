from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps


ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass(slots=True)
class ProcessedImage:
    image: Image.Image
    mime_type: str
    file_name: str
    original_size: int
    sha256: str
    width: int
    height: int


class ImageProcessingError(ValueError):
    pass


class ImageProcessor:
    def __init__(self, max_upload_bytes: int, image_max_dimension: int) -> None:
        self.max_upload_bytes = max_upload_bytes
        self.image_max_dimension = image_max_dimension

    def process(self, image_bytes: bytes, file_name: str | None = None) -> ProcessedImage:
        if not image_bytes:
            raise ImageProcessingError("Empty image upload.")

        if len(image_bytes) > self.max_upload_bytes:
            raise ImageProcessingError("Image exceeds the configured size limit.")

        extension = Path(file_name or "").suffix.lower()
        if extension and extension not in ALLOWED_EXTENSIONS:
            raise ImageProcessingError("Unsupported image extension.")

        digest = hashlib.sha256(image_bytes).hexdigest()

        try:
            with Image.open(io.BytesIO(image_bytes)) as opened:
                mime_type = Image.MIME.get(opened.format, "application/octet-stream")
                if mime_type not in ALLOWED_MIME_TYPES:
                    raise ImageProcessingError("Unsupported image type.")

                normalized = ImageOps.exif_transpose(opened).convert("RGB")
                normalized = self._resize(normalized)
                width, height = normalized.size
                return ProcessedImage(
                    image=normalized,
                    mime_type=mime_type,
                    file_name=file_name or "upload",
                    original_size=len(image_bytes),
                    sha256=digest,
                    width=width,
                    height=height,
                )
        except ImageProcessingError:
            raise
        except Exception as exc:  # pragma: no cover - defensive
            raise ImageProcessingError("Unable to process image.") from exc

    _MIN_DIMENSION = 640

    def _resize(self, image: Image.Image) -> Image.Image:
        width, height = image.size
        longest_edge = max(width, height)
        shortest_edge = min(width, height)

        if longest_edge > self.image_max_dimension:
            scale = self.image_max_dimension / float(longest_edge)
            new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
            return image.resize(new_size, Image.Resampling.LANCZOS)

        if shortest_edge < self._MIN_DIMENSION:
            scale = self._MIN_DIMENSION / float(shortest_edge)
            new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
            return image.resize(new_size, Image.Resampling.LANCZOS)

        return image

