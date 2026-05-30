"""AI Analysis Service — DeepSeek sentiment analysis with retry + caching.

Security rules (from .ai-skills/01-architecture-backend.md):
  - System prompt demands ONLY a JSON object — no markdown, no preamble.
  - Response is validated via json.loads + explicit field checks.
  - Retries use exponential backoff: delay = base_delay * 2^attempt.
  - On final failure the caller receives None — never an unhandled exception.
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from worker.redis_client import RedisClient

VALID_SENTIMENTS = frozenset({"BULLISH", "BEARISH", "NEUTRAL"})
SENTIMENT_TTL = 43200
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

_SYSTEM_PROMPT = (
    "You are an institutional-grade financial analyst. "
    "Respond with ONLY a valid JSON object — no markdown fences, "
    "no explanation, no trailing text. "
    'Schema: {"sentiment":"BULLISH"|"BEARISH"|"NEUTRAL",'
    '"confidence_score":<number 0-100>,'
    '"strategic_summary":"<max 3 sentences>"}'
)


def validate_ai_response(raw: str) -> dict[str, Any]:
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(f"Malformed JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("Response is not a JSON object")

    sentiment = data.get("sentiment")
    if sentiment not in VALID_SENTIMENTS:
        raise ValueError(f"Invalid sentiment: {sentiment!r}")

    score = data.get("confidence_score")
    if not isinstance(score, (int, float)) or not (0 <= score <= 100):
        raise ValueError(f"Invalid confidence_score: {score!r}")

    summary = data.get("strategic_summary")
    if not isinstance(summary, str) or len(summary.strip()) == 0:
        raise ValueError("Missing or empty strategic_summary")

    return {
        "sentiment": str(sentiment),
        "confidence_score": float(score),
        "strategic_summary": str(summary),
    }


def build_prompt(ticker: str, headlines: list[str]) -> str:
    bullet_list = "\n".join(f"- {h}" for h in headlines[:10])
    return (
        f"Analyse the current market sentiment for {ticker} based on "
        f"these recent headlines:\n{bullet_list}\n\n"
        "Return your analysis as the JSON object described in the system prompt."
    )


def call_deepseek_with_retry(
    prompt: str,
    api_key: str,
    *,
    max_retries: int = 3,
    base_delay: float = 1.0,
    timeout: float = 30.0,
    http_client: httpx.Client | None = None,
) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }

    last_error: Exception | None = None

    for attempt in range(max_retries):
        try:
            client = http_client or httpx.Client(timeout=timeout)
            try:
                response = client.post(DEEPSEEK_URL, json=payload, headers=headers)
                response.raise_for_status()
                body = response.json()
                return body["choices"][0]["message"]["content"]
            finally:
                if http_client is None:
                    client.close()
        except Exception as exc:
            last_error = exc
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)

    raise last_error  # type: ignore[misc]


def analyze_ticker_sentiment(
    ticker: str,
    headlines: list[str],
    api_key: str,
    redis_client: RedisClient | None = None,
    *,
    max_retries: int = 3,
    timeout: float = 30.0,
    http_client: httpx.Client | None = None,
) -> dict[str, Any] | None:
    if not headlines:
        return None

    prompt = build_prompt(ticker, headlines)

    try:
        raw_content = call_deepseek_with_retry(
            prompt,
            api_key,
            max_retries=max_retries,
            timeout=timeout,
            http_client=http_client,
        )
        validated = validate_ai_response(raw_content)
    except Exception:
        return None

    if redis_client is not None:
        redis_client.client.set(
            f"market:sentiment:{ticker}",
            json.dumps(validated),
            ex=SENTIMENT_TTL,
        )

    return validated
