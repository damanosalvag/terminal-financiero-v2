import numpy as np
import pandas as pd
import pytest

from worker.core.technical_analysis import (
    MIN_ROWS_FULL,
    calculate_adx,
    calculate_macd,
    calculate_mfi,
    calculate_obv,
    calculate_rsi,
    calculate_stochastic,
    calculate_vwap,
    detect_wyckoff_phase,
    run_all_technicals,
)


def _make_ohlcv(n: int, base: float = 100.0, trend: float = 0.001) -> pd.DataFrame:
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=n, freq="B")
    returns = np.random.normal(trend, 0.015, n)
    close = base * np.cumprod(1 + returns)
    high = close * (1.0 + np.abs(np.random.normal(0, 0.005, n)))
    low = close * (1.0 - np.abs(np.random.normal(0, 0.005, n)))
    open_p = close * (1.0 + np.random.normal(0, 0.003, n))
    volume = np.random.randint(1_000_000, 50_000_000, n).astype(float)
    return pd.DataFrame(
        {"Open": open_p, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )


def _make_steady_up(n: int) -> pd.DataFrame:
    close = np.arange(100.0, 100.0 + n, 1.0)
    return pd.DataFrame(
        {
            "Open": close - 0.5,
            "High": close + 0.5,
            "Low": close - 0.5,
            "Close": close,
            "Volume": np.full(n, 10_000_000.0),
        }
    )


def _make_steady_down(n: int) -> pd.DataFrame:
    close = np.arange(200.0, 200.0 - n, -1.0)
    return pd.DataFrame(
        {
            "Open": close + 0.5,
            "High": close + 0.5,
            "Low": close - 0.5,
            "Close": close,
            "Volume": np.full(n, 10_000_000.0),
        }
    )


class TestRSI:
    def test_within_bounds(self):
        df = _make_ohlcv(260)
        rsi = calculate_rsi(df)
        assert rsi is not None
        assert 0.0 <= rsi <= 100.0

    def test_steady_uptrend_high_rsi(self):
        df = _make_steady_up(100)
        rsi = calculate_rsi(df)
        assert rsi is not None
        assert rsi > 80.0

    def test_steady_downtrend_low_rsi(self):
        df = _make_steady_down(100)
        rsi = calculate_rsi(df)
        assert rsi is not None
        assert rsi < 20.0

    def test_insufficient_data_returns_none(self):
        df = _make_ohlcv(10)
        assert calculate_rsi(df) is None


class TestMACD:
    def test_returns_two_values(self):
        df = _make_ohlcv(260)
        macd_val, signal = calculate_macd(df)
        assert macd_val is not None
        assert signal is not None

    def test_uptrend_positive_macd(self):
        df = _make_steady_up(100)
        macd_val, _ = calculate_macd(df)
        assert macd_val is not None
        assert macd_val > 0.0

    def test_insufficient_data_returns_none(self):
        df = _make_ohlcv(20)
        macd_val, signal = calculate_macd(df)
        assert macd_val is None
        assert signal is None


class TestADX:
    def test_returns_value(self):
        df = _make_ohlcv(260)
        adx = calculate_adx(df)
        assert adx is not None
        assert 0.0 <= adx <= 100.0

    def test_strong_trend_high_adx(self):
        df = _make_steady_up(100)
        adx = calculate_adx(df)
        assert adx is not None
        assert adx > 20.0

    def test_insufficient_data(self):
        assert calculate_adx(_make_ohlcv(10)) is None


class TestOBV:
    def test_steady_up_positive_obv(self):
        df = _make_steady_up(50)
        obv = calculate_obv(df)
        assert obv is not None
        assert obv > 0.0

    def test_steady_down_negative_obv(self):
        df = _make_steady_down(50)
        obv = calculate_obv(df)
        assert obv is not None
        assert obv < 0.0

    def test_insufficient_data(self):
        assert calculate_obv(_make_ohlcv(1)) is None


class TestMFI:
    def test_within_bounds(self):
        df = _make_ohlcv(260)
        mfi = calculate_mfi(df)
        assert mfi is not None
        assert 0.0 <= mfi <= 100.0

    def test_insufficient_data(self):
        assert calculate_mfi(_make_ohlcv(10)) is None


class TestVWAP:
    def test_returns_value(self):
        df = _make_ohlcv(260)
        vwap = calculate_vwap(df)
        assert vwap is not None
        assert vwap > 0.0

    def test_empty_df(self):
        assert calculate_vwap(pd.DataFrame(columns=["High", "Low", "Close", "Volume"])) is None


class TestStochastic:
    def test_within_bounds(self):
        df = _make_ohlcv(260)
        k, d = calculate_stochastic(df)
        assert k is not None and d is not None
        assert 0.0 <= k <= 100.0
        assert 0.0 <= d <= 100.0

    def test_steady_up_high_k(self):
        df = _make_steady_up(50)
        k, _ = calculate_stochastic(df)
        assert k is not None
        assert k > 80.0

    def test_insufficient_data(self):
        k, d = calculate_stochastic(_make_ohlcv(5))
        assert k is None
        assert d is None


class TestWyckoff:
    def test_markup_phase(self):
        df = _make_steady_up(100)
        phase = detect_wyckoff_phase(df)
        assert phase == "markup"

    def test_markdown_phase(self):
        df = _make_steady_down(100)
        phase = detect_wyckoff_phase(df)
        assert phase == "markdown"

    def test_insufficient_data(self):
        assert detect_wyckoff_phase(_make_ohlcv(10)) is None


class TestRunAllTechnicals:
    def test_returns_all_keys(self):
        df = _make_ohlcv(260)
        result = run_all_technicals(df)
        expected_keys = {
            "rsi", "macd", "macd_signal", "adx", "obv", "mfi",
            "vwap", "stochastic_k", "stochastic_d", "wyckoff_phase",
        }
        assert expected_keys == set(result.keys())

    def test_all_values_populated_for_large_dataset(self):
        df = _make_ohlcv(260)
        result = run_all_technicals(df)
        for key in ["rsi", "macd", "macd_signal", "adx", "obv", "mfi", "vwap"]:
            assert result[key] is not None, f"{key} should not be None for 260-row dataset"
