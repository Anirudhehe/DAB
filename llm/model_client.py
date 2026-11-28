"""OpenAI-compatible chat-completions client.

Works with any provider that speaks the OpenAI chat-completions API
(OpenRouter, Groq, OpenAI, ...). Handles timeouts and retries, and never logs
the API key or request headers.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from config import LLMConfig

# Statuses worth retrying: rate limits and transient server errors.
RETRYABLE_STATUS = frozenset({408, 429, 500, 502, 503, 504})
MAX_BACKOFF_SECONDS = 4.0


class LLMError(RuntimeError):
    """The model call failed and could not be retried successfully."""


class ModelClient:
    """Minimal chat-completions client."""

    def __init__(self, config: LLMConfig, transport: httpx.BaseTransport | None = None) -> None:
        self._config = config
        # ``transport`` is only used by tests to stub the network.
        self._transport = transport
        self.last_latency_ms = 0.0
        self.last_prompt_tokens = 0
        self.last_completion_tokens = 0

    def complete(self, messages: list[dict[str, str]]) -> str:
        """Send messages and return the assistant's text content.

        Retries transient failures up to ``config.max_retries`` times, then
        raises :class:`LLMError`.
        """
        url = f"{self._config.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self._config.model,
            "messages": messages,
            "temperature": 0,
        }

        last_error: LLMError | None = None
        with httpx.Client(timeout=self._config.timeout, transport=self._transport) as client:
            for attempt in range(self._config.max_retries + 1):
                started = time.perf_counter()
                try:
                    response = client.post(url, headers=headers, json=payload)
                except httpx.HTTPError as exc:
                    last_error = LLMError(f"request failed: {type(exc).__name__}")
                else:
                    self.last_latency_ms = (time.perf_counter() - started) * 1000
                    if response.status_code == 200:
                        return self._read_content(response)
                    if response.status_code in RETRYABLE_STATUS:
                        last_error = LLMError(f"HTTP {response.status_code}")
                    else:
                        # Auth errors and bad requests will not fix themselves.
                        raise LLMError(
                            f"HTTP {response.status_code}: "
                            f"{self._redact(response.text[:200])}"
                        )

                if attempt < self._config.max_retries:
                    time.sleep(min(2**attempt * 0.5, MAX_BACKOFF_SECONDS))

        raise last_error or LLMError("model call failed")

    def _read_content(self, response: httpx.Response) -> str:
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"unexpected response shape: {type(exc).__name__}") from exc

        usage = data.get("usage") or {}
        self.last_prompt_tokens = int(usage.get("prompt_tokens") or 0)
        self.last_completion_tokens = int(usage.get("completion_tokens") or 0)
        if not isinstance(content, str) or not content.strip():
            raise LLMError("model returned empty content")
        return content

    def _redact(self, text: str) -> str:
        """Strip the API key from anything we might surface or log."""
        key = self._config.api_key
        return text.replace(key, "***") if key else text
