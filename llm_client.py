"""
llm_client.py — thin wrapper around OpenRouter (OpenAI-compatible API).

Centralises the LLM call so planner.py and executor.py share the same
retry / error-handling behaviour.

Retry strategy: exponential backoff (1s → 2s → 4s → 8s → 16s) with
up to MAX_RETRIES attempts. This is more forgiving for free-tier models
that occasionally time out or return 429 rate-limit responses.

Raises LLMUnavailableError after all retries are exhausted so callers
can propagate the error correctly — NO static fallback content is ever
produced inside this module.
"""

from __future__ import annotations

import logging
import os
import time

from openai import OpenAI

logger = logging.getLogger("llm_client")

OPENROUTER_BASE_URL  = "https://openrouter.ai/api/v1"
DEFAULT_MODEL        = os.environ.get("OPENROUTER_MODEL", "openrouter/free")
MAX_RETRIES          = 5          # up from 3
BACKOFF_BASE_SECONDS = 1.0        # 1 → 2 → 4 → 8 → 16 seconds


class LLMUnavailableError(Exception):
    """Raised when the LLM call fails after all retries are exhausted."""


_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise LLMUnavailableError("OPENROUTER_API_KEY is not set in environment variables.")
        _client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=api_key,
            default_headers={
                "HTTP-Referer": "https://github.com/divyaraj-agent-challenge",
                "X-Title":      "Autonomous Document Agent",
            },
        )
    return _client


def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.4,
    max_tokens: int | None = None,
) -> str:
    """
    Calls the LLM with exponential-backoff retry logic.

    Returns the model's text response (stripped of leading/trailing whitespace).
    Raises LLMUnavailableError if all retries are exhausted — the caller must
    handle this; no static placeholder text is returned here.
    """
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            client = _get_client()

            kwargs: dict = dict(
                model=DEFAULT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                temperature=temperature,
            )
            if max_tokens:
                kwargs["max_tokens"] = max_tokens

            response = client.chat.completions.create(**kwargs)
            content  = response.choices[0].message.content

            if not content or not content.strip():
                raise ValueError("LLM returned an empty response.")

            return content.strip()

        except Exception as exc:  # noqa: BLE001
            last_error = exc
            logger.warning(
                "LLM call attempt %d/%d failed: %s",
                attempt, MAX_RETRIES, repr(exc),
            )
            if attempt < MAX_RETRIES:
                wait = BACKOFF_BASE_SECONDS * (2 ** (attempt - 1))   # 1, 2, 4, 8, 16 s
                logger.info("Retrying in %.1fs…", wait)
                time.sleep(wait)

    logger.error(
        "LLM call failed after %d attempts. Last error: %s",
        MAX_RETRIES, repr(last_error),
    )
    raise LLMUnavailableError(
        f"LLM service did not respond after {MAX_RETRIES} attempts. "
        f"Last error: {last_error}"
    )
