from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from ..core.config import Settings

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class LLMResult:
    text: str
    provider: str


class LLMProvider(Protocol):
    def generate(self, payload: dict[str, Any]) -> str: ...


class MockLLMProvider:
    KNOWLEDGE_BASE = {
        "supervised learning": (
            "Supervised learning is a type of machine learning where a model learns from labeled examples. "
            "It uses those examples to make predictions on new data."
        ),
        "machine learning": (
            "Machine learning is a field of AI where systems learn patterns from data and improve at tasks without being explicitly programmed."
        ),
        "photosynthesis": (
            "Photosynthesis is the process plants use to turn light, water, and carbon dioxide into energy-rich sugars."
        ),
        "gravity": (
            "Gravity is the force that pulls objects with mass toward one another."
        ),
        "python": (
            "Python is a high-level programming language known for readable syntax and a large ecosystem."
        ),
        "binary search": (
            "Binary search is an efficient algorithm that repeatedly halves a sorted search space until the target is found or ruled out."
        ),
        "neural network": (
            "A neural network is a model inspired by the brain, built from layers of connected units that learn patterns from data."
        ),
    }

    def generate(self, payload: dict[str, Any]) -> str:
        text = (payload.get("text") or "").strip()
        intent = payload.get("intent") or "unknown"
        confidence = float(payload.get("confidence") or 0.0)

        if not text and confidence < 0.35:
            return (
                "I could not clearly read the image. "
                "Please retake it with better lighting, less blur, and closer framing."
            )

        lower = text.lower()

        for key, answer in self.KNOWLEDGE_BASE.items():
            if key in lower:
                return answer

        if intent == "summarize":
            return self._summarize(text, payload.get("visual_description"))
        if intent == "translate":
            return "This looks like a translation request. Connect a configured LLM provider to translate the text in the target language."
        if intent == "define":
            return f"This looks like a request to define: {text}. Connect a configured LLM provider for a precise definition."
        if intent == "solve":
            return "This looks like a problem-solving request. Connect a configured LLM provider to reason through the steps."
        if intent == "describe":
            return payload.get("visual_description") or "The image appears to contain readable content."
        if intent == "answer_question":
            if not text:
                return (
                    "I could not clearly read the question. "
                    "Please capture a sharper image and try again."
                )
            return (
                f"I can read the question as: {text}. "
                "Connect an LLM provider in the environment for a full answer."
            )
        if intent == "read_aloud":
            return text or "I can read the visible text, but there is nothing readable in this image."

        return (
            f"I can read: {text or 'an image with limited readable text'}. "
            "Connect an LLM provider to generate a more detailed answer."
        )

    def _summarize(self, text: str, visual_description: str | None) -> str:
        if not text:
            return visual_description or "I can see the image, but there is no readable text to summarize."
        words = text.split()
        if len(words) <= 30:
            return text
        return " ".join(words[:30]) + "..."


class OpenAICompatibleLLMProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate(self, payload: dict[str, Any]) -> str:
        if not self.settings.llm_base_url:
            raise RuntimeError("LLM base URL is not configured.")

        system_prompt = (
            "You are a helpful vision assistant. "
            "Answer the user's request using the supplied OCR and visual context. "
            "Be concise, speech-friendly, and do not use markdown, tables, or unnecessary introductions. "
            "When information is unclear, say so instead of inventing content."
        )
        user_prompt = json.dumps(payload, ensure_ascii=False)
        body = {
            "model": self.settings.llm_model,
            "temperature": self.settings.llm_temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        headers = {}
        if self.settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.llm_api_key}"

        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            response = client.post(url, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()

        try:
            return data["choices"][0]["message"]["content"].strip()
        except Exception as exc:  # pragma: no cover - defensive
            raise RuntimeError("Unexpected LLM response format.") from exc


class LLMService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        provider_name = settings.llm_provider.lower().strip()
        if provider_name == "openai_compatible":
            self.provider: LLMProvider = OpenAICompatibleLLMProvider(settings)
        else:
            self.provider = MockLLMProvider()

    def generate(self, payload: dict[str, Any]) -> LLMResult:
        try:
            text = self.provider.generate(payload)
            return LLMResult(text=text, provider=self.settings.llm_provider)
        except Exception as exc:
            logger.warning("LLM provider failed, falling back to mock mode: %s", exc)
            fallback = MockLLMProvider()
            return LLMResult(text=fallback.generate(payload), provider="mock")
