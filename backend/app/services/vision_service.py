from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Any

from PIL import ImageStat

try:
    import pytesseract
    from pytesseract import Output
except Exception:  # pragma: no cover - optional dependency safety
    pytesseract = None
    Output = None

from .image_processor import ProcessedImage


@dataclass(slots=True)
class VisionResult:
    text: str
    content_type: str
    visual_description: str | None
    confidence: float


class VisionService:
    def __init__(self, ocr_language: str = "eng") -> None:
        self.ocr_language = ocr_language

    def analyze(self, processed: ProcessedImage) -> VisionResult:
        if pytesseract is None:
            description = self._fallback_description(processed)
            return VisionResult(
                text="",
                content_type="image",
                visual_description=description,
                confidence=0.2,
            )

        try:
            data = pytesseract.image_to_data(
                processed.image,
                lang=self.ocr_language,
                output_type=Output.DICT,
            )
            words: list[str] = []
            confidences: list[float] = []
            for word, confidence in zip(data.get("text", []), data.get("conf", []), strict=False):
                if word and word.strip():
                    words.append(word.strip())
                try:
                    conf_value = float(confidence)
                    if conf_value >= 0:
                        confidences.append(conf_value)
                except (TypeError, ValueError):
                    continue

            text = self._normalize_text(" ".join(words))
            if not text:
                text = self._normalize_text(
                    pytesseract.image_to_string(processed.image, lang=self.ocr_language)
                )
            confidence = self._compute_confidence(confidences, text)
        except Exception:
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
            score = max(score, min(0.95, 0.35 + min(len(text), 200) / 400.0))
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
