from __future__ import annotations

import base64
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


class VisionLLMProvider:
    """Sends the raw image directly to a vision-capable model (e.g. Gemini)."""

    SYSTEM_PROMPT = (
        "You are a helpful visual assistant. "
        "Look at the image and respond in plain spoken language — no markdown, no bullet points, no tables. "
        "If the image contains a math problem, solve it step by step in plain words. "
        "If it contains a question, answer it directly and completely. "
        "If it contains a paragraph or text, read and respond to it. "
        "Be concise and speech-friendly."
    )

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate(self, payload: dict[str, Any]) -> str:
        if not self.settings.llm_base_url:
            raise RuntimeError("LLM base URL is not configured.")

        image_bytes: bytes = payload.get("image_bytes") or b""
        mime_type: str = payload.get("mime_type") or "image/png"
        user_prompt: str = (payload.get("user_prompt") or "").strip()

        if not image_bytes:
            raise RuntimeError("No image bytes provided to VisionLLMProvider.")

        b64 = base64.b64encode(image_bytes).decode()
        image_url = f"data:{mime_type};base64,{b64}"

        user_content: list[dict] = [
            {"type": "image_url", "image_url": {"url": image_url}},
        ]
        if user_prompt:
            user_content.append({"type": "text", "text": user_prompt})
        else:
            user_content.append({"type": "text", "text": "Please read and respond to the content in this image."})

        body = {
            "model": self.settings.llm_model,
            "temperature": self.settings.llm_temperature,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        }

        headers = {}
        if self.settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.llm_api_key}"

        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            response = client.post(url, json=body, headers=headers)
            if response.status_code == 429:
                import time
                time.sleep(3)
                response = client.post(url, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()

        try:
            return data["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            raise RuntimeError("Unexpected LLM response format.") from exc


class OpenAICompatibleLLMProvider:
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
        user_prompt = (payload.get("user_prompt") or "").strip()
        intent = payload.get("intent") or "unknown"
        confidence = float(payload.get("confidence") or 0.0)

        if not text:
            return (
                "I could not clearly read the image. "
                "Please retake it with better lighting, less blur, and closer framing."
            )

        # If user gave an explicit prompt, honour it directly
        if user_prompt:
            return (
                f"The image contains: {text}. "
                f"User instruction: {user_prompt}. "
                "Connect an LLM provider in the environment for a full answer."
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

        text = (payload.get("text") or "").strip()
        user_prompt = (payload.get("user_prompt") or "").strip()
        visual_description = payload.get("visual_description") or ""

        system_prompt = (
            "You are a helpful vision assistant. "
            "You receive text extracted from an image via OCR, plus an optional user instruction. "
            "Answer clearly and concisely in plain spoken language — no markdown, no bullet points, no tables. "
            "If the extracted text is a math problem, solve it step by step in plain words. "
            "If it is a question, answer it directly. "
            "If it is a paragraph, summarize it. "
            "Never say you cannot see the image — you have the OCR text."
        )

        user_parts = []
        if text:
            user_parts.append(f"Text extracted from the image:\n{text}")
        if visual_description:
            user_parts.append(f"Visual context: {visual_description}")
        if user_prompt:
            user_parts.append(f"User instruction: {user_prompt}")
        user_message = "\n\n".join(user_parts) or "No text could be extracted from the image."

        body = {
            "model": self.settings.llm_model,
            "temperature": self.settings.llm_temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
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
        except Exception as exc:
            raise RuntimeError("Unexpected LLM response format.") from exc


class LLMService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        provider_name = settings.llm_provider.lower().strip()
        if provider_name == "vision":
            self.provider: LLMProvider = VisionLLMProvider(settings)
        elif provider_name in ("openai_compatible", "openrouter"):
            self.provider = OpenAICompatibleLLMProvider(settings)
        else:
            self.provider = MockLLMProvider()

    def generate(self, payload: dict[str, Any]) -> LLMResult:
        try:
            text = self.provider.generate(payload)
            return LLMResult(text=text, provider=self.settings.llm_provider)
        except Exception as exc:
            logger.warning("LLM provider failed: %s", exc)
            return LLMResult(text="I was unable to process the image. Please try again.", provider="error")
