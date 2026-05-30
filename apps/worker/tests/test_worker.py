import json
from unittest.mock import patch

import pandas as pd
import pytest

import fakeredis

from worker.redis_client import RedisClient
from worker.market_data_worker import fetch_batch_prices, push_prices_to_redis, run_market_update


def _make_multi_index_df() -> pd.DataFrame:
    index = pd.DatetimeIndex(["2024-07-15"], name="Date")
    columns = pd.MultiIndex.from_tuples(
        [
            ("Close", "AAPL"),
            ("Close", "MSFT"),
            ("High", "AAPL"),
            ("High", "MSFT"),
            ("Low", "AAPL"),
            ("Low", "MSFT"),
            ("Open", "AAPL"),
            ("Open", "MSFT"),
            ("Volume", "AAPL"),
            ("Volume", "MSFT"),
        ],
        names=["Price", "Ticker"],
    )
    data = [[185.92, 388.47, 186.50, 389.20, 184.80, 387.10, 185.10, 387.50, 50000000, 30000000]]
    return pd.DataFrame(data, index=index, columns=columns)


@pytest.fixture()
def fake_redis():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture()
def redis_client(fake_redis):
    return RedisClient(client=fake_redis)


class TestFetchBatchPrices:
    @patch("worker.market_data_worker.yf.download")
    def test_parses_multi_index_two_tickers(self, mock_download):
        mock_download.return_value = _make_multi_index_df()

        prices = fetch_batch_prices(["AAPL", "MSFT"])

        assert "AAPL" in prices
        assert "MSFT" in prices

        aapl = prices["AAPL"]
        assert aapl["price"] == 185.92
        assert aapl["open"] == 185.10
        assert aapl["high"] == 186.50
        assert aapl["low"] == 184.80
        assert aapl["volume"] == 50000000

        expected_change = 185.92 - 185.10
        expected_pct = (expected_change / 185.10) * 100.0
        assert aapl["change"] == pytest.approx(expected_change, rel=1e-9)
        assert aapl["change_percent"] == pytest.approx(expected_pct, rel=1e-9)

        msft = prices["MSFT"]
        assert msft["price"] == 388.47
        assert msft["open"] == 387.50
        assert msft["volume"] == 30000000

    @patch("worker.market_data_worker.yf.download")
    def test_handles_empty_dataframe(self, mock_download):
        mock_download.return_value = pd.DataFrame()
        prices = fetch_batch_prices(["AAPL"])
        assert prices == {}

    def test_handles_empty_ticker_list(self):
        prices = fetch_batch_prices([])
        assert prices == {}

    @patch("worker.market_data_worker.yf.download")
    def test_skips_tickers_with_nan_values(self, mock_download):
        index = pd.DatetimeIndex(["2024-07-15"], name="Date")
        columns = pd.MultiIndex.from_tuples(
            [
                ("Close", "AAPL"),
                ("Close", "BAD"),
                ("High", "AAPL"),
                ("High", "BAD"),
                ("Low", "AAPL"),
                ("Low", "BAD"),
                ("Open", "AAPL"),
                ("Open", "BAD"),
                ("Volume", "AAPL"),
                ("Volume", "BAD"),
            ],
            names=["Price", "Ticker"],
        )
        data = [[185.92, float("nan"), 186.50, float("nan"), 184.80, float("nan"), 185.10, float("nan"), 50000000, 0]]
        mock_download.return_value = pd.DataFrame(data, index=index, columns=columns)

        prices = fetch_batch_prices(["AAPL", "BAD"])
        assert "AAPL" in prices
        assert "BAD" not in prices

    @patch("worker.market_data_worker.yf.download")
    def test_preserves_float_precision(self, mock_download):
        index = pd.DatetimeIndex(["2024-07-15"], name="Date")
        columns = pd.MultiIndex.from_tuples(
            [
                ("Close", "AAPL"),
                ("Close", "MSFT"),
                ("High", "AAPL"),
                ("High", "MSFT"),
                ("Low", "AAPL"),
                ("Low", "MSFT"),
                ("Open", "AAPL"),
                ("Open", "MSFT"),
                ("Volume", "AAPL"),
                ("Volume", "MSFT"),
            ],
            names=["Price", "Ticker"],
        )
        data = [[185.9237, 388.4712, 186.5001, 389.2003, 184.8099, 387.1004, 185.1034, 387.5021, 50000000, 30000000]]
        mock_download.return_value = pd.DataFrame(data, index=index, columns=columns)

        prices = fetch_batch_prices(["AAPL", "MSFT"])

        assert prices["AAPL"]["price"] == 185.9237
        assert prices["AAPL"]["open"] == 185.1034
        change = 185.9237 - 185.1034
        assert prices["AAPL"]["change"] == pytest.approx(change, rel=1e-12)


class TestRedisClient:
    def test_push_and_get_market_price(self, redis_client):
        prices = {
            "AAPL": {"price": 185.92, "open": 185.10, "change": 0.82},
            "MSFT": {"price": 388.47, "open": 387.50, "change": 0.97},
        }

        count = redis_client.push_market_prices(prices)
        assert count == 2

        aapl = redis_client.get_market_price("AAPL")
        assert aapl is not None
        assert aapl["price"] == 185.92
        assert aapl["change"] == 0.82

        msft = redis_client.get_market_price("MSFT")
        assert msft is not None
        assert msft["price"] == 388.47

    def test_correct_key_naming_convention(self, fake_redis, redis_client):
        redis_client.push_market_prices({"NVDA": {"price": 875.00}})
        raw = fake_redis.get("market:price:NVDA")
        assert raw is not None
        parsed = json.loads(raw)
        assert parsed["price"] == 875.00

    def test_get_nonexistent_ticker_returns_none(self, redis_client):
        assert redis_client.get_market_price("GHOST") is None

    def test_push_empty_dict_returns_zero(self, redis_client):
        assert redis_client.push_market_prices({}) == 0

    def test_overwrites_existing_key(self, redis_client):
        redis_client.push_market_prices({"AAPL": {"price": 180.00}})
        redis_client.push_market_prices({"AAPL": {"price": 185.92}})
        result = redis_client.get_market_price("AAPL")
        assert result["price"] == 185.92

    def test_values_stored_as_json(self, fake_redis, redis_client):
        data = {"price": 185.92, "open": 185.10, "high": 186.50, "low": 184.80, "volume": 50000000}
        redis_client.push_market_prices({"AAPL": data})
        raw = fake_redis.get("market:price:AAPL")
        parsed = json.loads(raw)
        assert parsed == data


class TestPushPricesToRedis:
    @patch("worker.market_data_worker.yf.download")
    def test_push_prices_integration(self, mock_download, redis_client):
        mock_download.return_value = _make_multi_index_df()

        prices = fetch_batch_prices(["AAPL", "MSFT"])
        count = push_prices_to_redis(redis_client, prices)

        assert count == 2

        aapl = redis_client.get_market_price("AAPL")
        assert aapl is not None
        assert aapl["price"] == 185.92
        assert aapl["volume"] == 50000000

        msft = redis_client.get_market_price("MSFT")
        assert msft is not None
        assert msft["price"] == 388.47

    @patch("worker.market_data_worker.yf.download")
    def test_run_market_update_end_to_end(self, mock_download, redis_client):
        mock_download.return_value = _make_multi_index_df()

        count = run_market_update(redis_client, ["AAPL", "MSFT"])
        assert count == 2

        aapl = redis_client.get_market_price("AAPL")
        msft = redis_client.get_market_price("MSFT")
        assert aapl["price"] == 185.92
        assert msft["price"] == 388.47
        assert aapl["change"] == pytest.approx(185.92 - 185.10, rel=1e-9)
