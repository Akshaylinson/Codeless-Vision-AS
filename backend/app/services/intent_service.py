from __future__ import annotations

from dataclasses import dataclass


SUPPORTED_INTENTS = {
    "answer_question",
    "explain",
    "summarize",
    "translate",
    "define",
    "solve",
    "describe",
    "analyze",
    "read_aloud",
    "identify",
    "compare",
    "unknown",
}


@dataclass(slots=True)
class IntentResult:
    intent: str
    confidence: float


class IntentService:
    def classify(
        self,
        text: str,
        content_type: str,
        visual_description: str | None,
    ) -> IntentResult:
        lower = " ".join(text.lower().split())

        if not lower and visual_description:
            return IntentResult(intent="describe", confidence=0.68)

        keyword_map = [
            ("summarize", "summarize", 0.96),
            ("summarise", "summarize", 0.96),
            ("translate", "translate", 0.95),
            ("define", "define", 0.94),
            ("meaning of", "define", 0.88),
            ("solve", "solve", 0.94),
            ("calculate", "solve", 0.88),
            ("compare", "compare", 0.93),
            ("vs", "compare", 0.82),
            ("versus", "compare", 0.82),
            ("describe", "describe", 0.92),
            ("explain", "explain", 0.92),
            ("identify", "identify", 0.92),
            ("read aloud", "read_aloud", 0.9),
            ("read this", "read_aloud", 0.84),
            ("analyze", "analyze", 0.92),
            ("analyse", "analyze", 0.92),
        ]

        for needle, intent, confidence in keyword_map:
            if needle in lower:
                return IntentResult(intent=intent, confidence=confidence)

        if self._looks_like_question(lower, content_type):
            return IntentResult(intent="answer_question", confidence=0.9)

        if content_type == "paragraph":
            return IntentResult(intent="summarize", confidence=0.72)

        if content_type == "image" and visual_description:
            return IntentResult(intent="describe", confidence=0.66)

        return IntentResult(intent="unknown", confidence=0.45)

    def _looks_like_question(self, text: str, content_type: str) -> bool:
        if "?" in text:
            return True
        prefixes = (
            "what ",
            "what's ",
            "how ",
            "why ",
            "when ",
            "where ",
            "who ",
            "which ",
            "can ",
            "could ",
            "should ",
            "would ",
            "is ",
            "are ",
            "do ",
            "does ",
            "did ",
        )
        return content_type == "question" or text.startswith(prefixes)

