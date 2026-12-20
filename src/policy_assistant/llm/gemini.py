"""Google Gemini provider over the public REST API (no SDK dependency).

Notes for maintainers:
* The API key is sent in the `x-goog-api-key` header, never in the URL, so it does not
  leak into logs or proxy access logs.
* Temperature/top_p/top_k are deliberately not sent: newer Gemini models reject them.
* Only the user turn is sent after the system instruction, since recent Gemini models
  reject requests whose last turn is not a user turn.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

import httpx

from policy_assistant.llm.base import LLMError

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
RETRYABLE_STATUS = frozenset({408, 429, 500, 502, 503, 504})

log = logging.getLogger(__name__)


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        timeout_seconds: float = 20.0,
        max_attempts: int = 3,
        max_output_tokens: int = 1024,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ValueError("api_key is required")
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        self._api_key = api_key
        self._model = model
        self._max_attempts = max_attempts
        self._max_output_tokens = max_output_tokens
        self._sleep = sleep
        self._client = httpx.Client(base_url=API_BASE, timeout=timeout_seconds, transport=transport)

    def _payload(self, system: str, user: str) -> dict[str, Any]:
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": self._max_output_tokens},
        }

    def generate(self, system: str, user: str) -> str:
        url = f"/models/{self._model}:generateContent"
        headers = {"x-goog-api-key": self._api_key, "content-type": "application/json"}
        payload = self._payload(system, user)
        last_error: LLMError | None = None
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = self._client.post(url, json=payload, headers=headers)
            except httpx.TimeoutException as exc:
                last_error = LLMError("Gemini request timed out", retryable=True)
                last_error.__cause__ = exc
            except httpx.HTTPError as exc:
                last_error = LLMError("Gemini network error", retryable=True)
                last_error.__cause__ = exc
            else:
                if response.status_code == 200:
                    return self._extract_text(response.json())
                retryable = response.status_code in RETRYABLE_STATUS
                last_error = LLMError(
                    f"Gemini returned HTTP {response.status_code}", retryable=retryable
                )
                if not retryable:
                    raise last_error
            if attempt < self._max_attempts:
                delay = 0.5 * (2 ** (attempt - 1))
                log.warning("Gemini attempt %d failed (%s); retrying", attempt, last_error)
                self._sleep(delay)
        assert last_error is not None
        raise last_error

    @staticmethod
    def _extract_text(body: dict[str, Any]) -> str:
        try:
            parts = body["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts).strip()
        except (KeyError, IndexError, TypeError) as exc:
            # Safety blocks and empty candidates arrive as 200 without text.
            raise LLMError("Gemini returned no usable text", retryable=False) from exc
        if not text:
            raise LLMError("Gemini returned an empty answer", retryable=False)
        return text

    def close(self) -> None:
        self._client.close()
