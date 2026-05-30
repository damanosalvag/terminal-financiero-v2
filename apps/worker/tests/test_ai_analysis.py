import json
from unittest.mock import MagicMock, patch

import fakeredis
import httpx
import pytest

from worker.redis_client import RedisClient
from worker.services.ai_analysis_service import (
    SENTIMENT_TTL,
    analyze_ticker_sentiment,
    build_prompt,
    call_deepseek_with_retry,
    validate_ai_response,
)

VALID_JSON = json.dumps(
    {
        "sentiment": "BULLISH",
        "confidence_score": 85,
        "strategic_summary": "Strong upward momentum driven by earnings beat.",
    }
)


def _mock_client_ok(content: str = VALID_JSON) -> MagicMock:
    resp = MagicMock()
    resp.json.return_value = {
        "choices": [{"message": {"content": content}}]
    }
    resp.raise_for_status = MagicMock()
    client = MagicMock(spec=httpx.Client)
    client.post.return_value = resp
    return client


def _mock_client_timeout() -> MagicMock:
    client = MagicMock(spec=httpx.Client)
    client.post.side_effect = httpx.TimeoutException("Connection timed out")
    return client


class TestValidateAIResponse:
    def test_valid_bullish(self):
        result = validate_ai_response(VALID_JSON)
        assert result["sentiment"] == "BULLISH"
        assert result["confidence_score"] == 85.0
        assert isinstance(result["strategic_summary"], str)

    def test_valid_bearish(self):
        raw = json.dumps(
            {
                "sentiment": "BEARISH",
                "confidence_score": 40,
                "strategic_summary": "Weak guidance.",
            }
        )
        result = validate_ai_response(raw)
        assert result["sentiment"] == "BEARISH"

    def test_valid_neutral(self):
        raw = json.dumps(
            {
                "sentiment": "NEUTRAL",
                "confidence_score": 50,
                "strategic_summary": "Mixed signals.",
            }
        )
        assert validate_ai_response(raw)["sentiment"] == "NEUTRAL"

    def test_malformed_json_raises(self):
        with pytest.raises(ValueError, match="Malformed JSON"):
            validate_ai_response("not json at all {{{")

    def test_invalid_sentiment_raises(self):
        raw = json.dumps(
            {
                "sentiment": "MAYBE",
                "confidence_score": 50,
                "strategic_summary": "Unclear.",
            }
        )
        with pytest.raises(ValueError, match="Invalid sentiment"):
            validate_ai_response(raw)

    def test_score_out_of_range_raises(self):
        raw = json.dumps(
            {
                "sentiment": "BULLISH",
                "confidence_score": 150,
                "strategic_summary": "Too confident.",
            }
        )
        with pytest.raises(ValueError, match="confidence_score"):
            validate_ai_response(raw)

    def test_negative_score_raises(self):
        raw = json.dumps(
            {
                "sentiment": "BULLISH",
                "confidence_score": -5,
                "strategic_summary": "Negative.",
            }
        )
        with pytest.raises(ValueError, match="confidence_score"):
            validate_ai_response(raw)

    def test_missing_summary_raises(self):
        raw = json.dumps({"sentiment": "BULLISH", "confidence_score": 50})
        with pytest.raises(ValueError, match="summary"):
            validate_ai_response(raw)

    def test_empty_summary_raises(self):
        raw = json.dumps(
            {
                "sentiment": "BULLISH",
                "confidence_score": 50,
                "strategic_summary": "   ",
            }
        )
        with pytest.raises(ValueError, match="summary"):
            validate_ai_response(raw)

    def test_not_a_dict_raises(self):
        with pytest.raises(ValueError, match="not a JSON object"):
            validate_ai_response("[1,2,3]")

    def test_score_as_string_raises(self):
        raw = json.dumps(
            {
                "sentiment": "BULLISH",
                "confidence_score": "eighty",
                "strategic_summary": "Bad type.",
            }
        )
        with pytest.raises(ValueError, match="confidence_score"):
            validate_ai_response(raw)


class TestBuildPrompt:
    def test_includes_ticker(self):
        prompt = build_prompt("AAPL", ["Apple beats earnings"])
        assert "AAPL" in prompt

    def test_includes_headlines(self):
        prompt = build_prompt("TSLA", ["Tesla surges", "EV demand rises"])
        assert "Tesla surges" in prompt
        assert "EV demand rises" in prompt

    def test_limits_to_ten_headlines(self):
        headlines = [f"Headline {i}" for i in range(20)]
        prompt = build_prompt("MSFT", headlines)
        assert "Headline 9" in prompt
        assert "Headline 10" not in prompt


class TestCallDeepseekWithRetry:
    def test_successful_call(self):
        client = _mock_client_ok()
        result = call_deepseek_with_retry(
            "test prompt", "fake-key", http_client=client, base_delay=0.0
        )
        assert result == VALID_JSON
        assert client.post.call_count == 1

    @patch("worker.services.ai_analysis_service.time.sleep")
    def test_retries_on_failure_then_succeeds(self, mock_sleep):
        client = MagicMock(spec=httpx.Client)
        resp = MagicMock()
        resp.json.return_value = {"choices": [{"message": {"content": VALID_JSON}}]}
        resp.raise_for_status = MagicMock()
        client.post.side_effect = [
            httpx.TimeoutException("timeout"),
            resp,
        ]

        result = call_deepseek_with_retry(
            "test", "key", http_client=client, base_delay=0.01
        )
        assert result == VALID_JSON
        assert client.post.call_count == 2
        mock_sleep.assert_called_once()

    @patch("worker.services.ai_analysis_service.time.sleep")
    def test_exponential_backoff_delays(self, mock_sleep):
        client = _mock_client_timeout()

        with pytest.raises(httpx.TimeoutException):
            call_deepseek_with_retry(
                "test", "key", max_retries=3, base_delay=1.0, http_client=client
            )

        assert client.post.call_count == 3
        delays = [call.args[0] for call in mock_sleep.call_args_list]
        assert delays == pytest.approx([1.0, 2.0])

    def test_timeout_raises_after_all_retries(self):
        client = _mock_client_timeout()
        with pytest.raises(httpx.TimeoutException):
            call_deepseek_with_retry(
                "test", "key", max_retries=1, http_client=client
            )


class TestAnalyzeTickerSentiment:
    def test_successful_analysis_returns_validated(self):
        client = _mock_client_ok()
        result = analyze_ticker_sentiment(
            "AAPL",
            ["Apple beats earnings"],
            "fake-key",
            http_client=client,
        )
        assert result is not None
        assert result["sentiment"] == "BULLISH"
        assert result["confidence_score"] == 85.0

    def test_caches_in_redis(self):
        fake = fakeredis.FakeRedis(decode_responses=True)
        rc = RedisClient(client=fake)
        client = _mock_client_ok()

        analyze_ticker_sentiment(
            "AAPL",
            ["Good news"],
            "fake-key",
            redis_client=rc,
            http_client=client,
        )

        raw = fake.get("market:sentiment:AAPL")
        assert raw is not None
        cached = json.loads(raw)
        assert cached["sentiment"] == "BULLISH"

        ttl = fake.ttl("market:sentiment:AAPL")
        assert 0 < ttl <= SENTIMENT_TTL

    @patch("worker.services.ai_analysis_service.time.sleep")
    def test_timeout_returns_none(self, _):
        client = _mock_client_timeout()
        result = analyze_ticker_sentiment(
            "AAPL",
            ["Headline"],
            "fake-key",
            max_retries=1,
            http_client=client,
        )
        assert result is None

    def test_malformed_ai_response_returns_none(self):
        client = _mock_client_ok(content="This is not JSON")
        result = analyze_ticker_sentiment(
            "AAPL",
            ["Headline"],
            "fake-key",
            http_client=client,
        )
        assert result is None

    def test_empty_headlines_returns_none(self):
        result = analyze_ticker_sentiment("AAPL", [], "fake-key")
        assert result is None

    def test_does_not_cache_on_failure(self):
        fake = fakeredis.FakeRedis(decode_responses=True)
        rc = RedisClient(client=fake)
        client = _mock_client_ok(content="bad json!!!")

        analyze_ticker_sentiment(
            "AAPL",
            ["News"],
            "fake-key",
            redis_client=rc,
            http_client=client,
        )
        assert fake.get("market:sentiment:AAPL") is None
