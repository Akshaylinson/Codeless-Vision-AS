from __future__ import annotations

import base64
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from ..core.config import Settings

logger = logging.getLogger(__name__)

# All free vision-capable models on OpenRouter, best-first
FREE_VISION_MODELS = [
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-nano-12b-v2-vl:free",
    "dots-studio/dots-3-note-preview:free",
    "google/gemma-4-26b-a4b-it:free",  # second slot as extra fallback
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
]

# How long (seconds) to back off a model after a 429
_COOLDOWN_SECONDS = 60


@dataclass(slots=True)
class LLMResult:
    text: str
    provider: str


class LLMProvider(Protocol):
    def generate(self, payload: dict[str, Any]) -> str: ...


class VisionLLMProvider:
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
        # primary model from .env first, then the rest
        primary = settings.llm_model.strip()
        self._models: list[str] = [primary] + [m for m in FREE_VISION_MODELS if m != primary]
        self._cooldowns: dict[str, float] = {}  # model -> earliest retry time

    def _available_models(self) -> list[str]:
        now = time.monotonic()
        return [m for m in self._models if self._cooldowns.get(m, 0) <= now]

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
            {"type": "text", "text": user_prompt or "Please read and respond to the content in this image."},
        ]

        headers = {}
        if self.settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.llm_api_key}"

        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        last_error: Exception | None = None

        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            for model in self._available_models():
                body = {
                    "model": model,
                    "temperature": self.settings.llm_temperature,
                    "messages": [
                        {"role": "system", "content": self.SYSTEM_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                }
                try:
                    response = client.post(url, json=body, headers=headers)
                    if response.status_code == 429:
                        self._cooldowns[model] = time.monotonic() + _COOLDOWN_SECONDS
                        logger.warning("Model %s rate-limited (429), trying next.", model)
                        continue
                    if response.status_code == 404:
                        self._cooldowns[model] = time.monotonic() + 3600  # gone, skip for an hour
                        logger.warning("Model %s not found (404), skipping.", model)
                        continue
                    response.raise_for_status()
                    data = response.json()
                    text = data["choices"][0]["message"]["content"].strip()
                    logger.info("Vision response from model: %s", model)
                    return text
                except (KeyError, IndexError) as exc:
                    last_error = exc
                    logger.warning("Unexpected response format from %s: %s", model, exc)
                    continue
                except httpx.HTTPStatusError as exc:
                    last_error = exc
                    logger.warning("HTTP error from %s: %s", model, exc)
                    continue

        raise RuntimeError(
            f"All vision models exhausted or rate-limited. Last error: {last_error}"
        )


class MockLLMProvider:
    def generate(self, payload: dict[str, Any]) -> str:
        text = (payload.get("text") or "").strip()
        if not text:
            return "I could not read the image. Please try again with a clearer image."
        return f"I can read: {text}. Connect an LLM provider for a full answer."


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
            "Answer clearly in plain spoken language — no markdown, no bullet points. "
            "If the text is a math problem, solve it step by step in plain words."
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
