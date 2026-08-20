from __future__ import annotations

import re


class SpeechCleaner:
    def clean(self, text: str) -> str:
        cleaned = text
        cleaned = re.sub(r"```.*?```", " ", cleaned, flags=re.S)
        cleaned = re.sub(r"`([^`]*)`", r"\1", cleaned)
        cleaned = re.sub(r"^#{1,6}\s+", "", cleaned, flags=re.M)
        cleaned = re.sub(r"^\s*[-*•]\s+", "", cleaned, flags=re.M)
        cleaned = re.sub(r"\[(.*?)\]\((.*?)\)", r"\1", cleaned)
        cleaned = re.sub(r"[*_~]", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip()

