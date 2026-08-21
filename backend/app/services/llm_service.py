from __future__ import annotations

import base64
import logging
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from ..core.config import Settings

logger = logging.getLogger(__name__)

# OpenRouter fallback models, best-first
_OPENROUTER_FALLBACK_MODELS = [
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-nano-12b-v2-vl:free",
    "dots-studio/dots-3-note-preview:free",
]

_COOLDOWN_SECONDS = 60
_NOT_FOUND_COOLDOWN = 3600

SYSTEM_PROMPT = (
    "You are a helpful academic assistant that solves problems clearly and concisely. "
    "Always respond in plain text only — absolutely no LaTeX, no dollar signs, no markdown, no asterisks, no bullet points, no tables. "
    "Write all math in plain spoken English: write fractions as 'numerator over denominator', "
    "write exponents as 'z squared' or 'z cubed', write limits as 'the limit as z approaches i', "
    "write residues as 'the residue of f at z equals i'. "
    "Structure your answer for math problems like this: "
    "State what is given. Factor or simplify if needed. State the poles. "
    "Calculate each residue one at a time using the simple pole formula. State the final answer clearly. "
    "Keep each step short — one or two sentences maximum. "
    "Do not add introductions, summaries, or extra commentary."
)


@dataclass(slots=True)
class LLMResult:
    text: str
    provider: str


class LLMProvider(Protocol):
    def generate(self, payload: dict[str, Any]) -> str: ...


class VisionLLMProvider:
    """Primary: Google AI Studio (1500 req/day free). Fallback: OpenRouter model rotation."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._cooldowns: dict[str, float] = {}

    def _is_available(self, key: str) -> bool:
        return self._cooldowns.get(key, 0) <= time.monotonic()

    def _cooldown(self, key: str, seconds: float) -> None:
        self._cooldowns[key] = time.monotonic() + seconds

    def _build_messages(self, image_bytes: bytes, mime_type: str, user_prompt: str) -> list[dict]:
        b64 = base64.b64encode(image_bytes).decode()
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                {"type": "text", "text": user_prompt or "Please read and respond to the content in this image."},
            ]},
        ]

    def _post(self, client: httpx.Client, url: str, model: str, messages: list[dict], api_key: str) -> httpx.Response:
        return client.post(
            url,
            json={
                "model": model,
                "temperature": self.settings.llm_temperature,
                "messages": messages,
            },
            headers={"Authorization": f"Bearer {api_key}"},
        )

    def _extract_text(self, response: httpx.Response) -> str:
        return response.json()["choices"][0]["message"]["content"].strip()

    def generate(self, payload: dict[str, Any]) -> str:
        image_bytes: bytes = payload.get("image_bytes") or b""
        mime_type: str = payload.get("mime_type") or "image/png"
        user_prompt: str = (payload.get("user_prompt") or "").strip()

        if not image_bytes:
            raise RuntimeError("No image bytes provided.")

        messages = self._build_messages(image_bytes, mime_type, user_prompt)
        last_error: Exception | None = None

        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:

            # --- Primary: pluggable vision LLM ---
            primary_key = self.settings.primary_llm_api_key
            primary_url = self.settings.primary_llm_base_url.rstrip("/") + "/chat/completions" if self.settings.primary_llm_base_url else ""
            primary_model = self.settings.primary_llm_model

            if primary_key and primary_url and self._is_available("primary"):
                try:
                    resp = self._post(client, primary_url, primary_model, messages, primary_key)
                    if resp.status_code == 429:
                        self._cooldown("primary", _COOLDOWN_SECONDS)
                        logger.warning("Primary LLM rate-limited (429), falling back to OpenRouter.")
                    elif resp.status_code in (200, 201):
                        text = self._extract_text(resp)
                        logger.info("Response from primary LLM: %s", primary_model)
                        return text
                    else:
                        resp.raise_for_status()
                except (KeyError, IndexError) as exc:
                    last_error = exc
                    logger.warning("Unexpected response from primary LLM: %s", exc)
                except httpx.HTTPStatusError as exc:
                    last_error = exc
                    logger.warning("HTTP error from primary LLM (%s): %s", primary_url, exc)
                except httpx.TimeoutException as exc:
                    last_error = exc
                    self._cooldown("primary", _COOLDOWN_SECONDS)
                    logger.warning("Primary LLM timed out, falling back to OpenRouter.")
            elif not primary_key:
                logger.info("PRIMARY_LLM_API_KEY not set, skipping primary LLM.")

            # --- Fallback: OpenRouter model rotation ---
            openrouter_key = self.settings.llm_api_key
            openrouter_url = (self.settings.llm_base_url or "https://openrouter.ai/api/v1").rstrip("/") + "/chat/completions"

            if not openrouter_key:
                raise RuntimeError("Neither GEMINI_API_KEY nor LLM_API_KEY is configured.")

            for model in _OPENROUTER_FALLBACK_MODELS:
                if not self._is_available(model):
                    continue
                try:
                    resp = self._post(client, openrouter_url, model, messages, openrouter_key)
                    if resp.status_code == 429:
                        self._cooldown(model, _COOLDOWN_SECONDS)
                        logger.warning("OpenRouter model %s rate-limited, trying next.", model)
                        continue
                    if resp.status_code == 404:
                        self._cooldown(model, _NOT_FOUND_COOLDOWN)
                        logger.warning("OpenRouter model %s not found, skipping.", model)
                        continue
                    resp.raise_for_status()
                    text = self._extract_text(resp)
                    logger.info("Response from OpenRouter fallback model: %s", model)
                    return text
                except (KeyError, IndexError) as exc:
                    last_error = exc
                    logger.warning("Unexpected response from %s: %s", model, exc)
                except httpx.HTTPStatusError as exc:
                    last_error = exc
                    logger.warning("HTTP error from %s: %s", model, exc)

        raise RuntimeError(f"All providers exhausted. Last error: {last_error}")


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
                {"role": "system", "content": SYSTEM_PROMPT},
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
            return response.json()["choices"][0]["message"]["content"].strip()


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
