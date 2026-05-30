from __future__ import annotations

from typing import Any

import pandas as pd
import yfinance as yf

from worker.redis_client import RedisClient


def fetch_batch_prices(tickers: list[str]) -> dict[str, dict[str, Any]]:
    if not tickers:
        return {}

    df: pd.DataFrame = yf.download(tickers, period="1d", progress=False)

    if df.empty:
        return {}

    prices: dict[str, dict[str, Any]] = {}

    if isinstance(df.columns, pd.MultiIndex):
        available_tickers = df.columns.get_level_values(1).unique().tolist()
        for ticker in available_tickers:
            try:
                close = float(df[("Close", ticker)].iloc[-1])
                open_ = float(df[("Open", ticker)].iloc[-1])
                high = float(df[("High", ticker)].iloc[-1])
                low = float(df[("Low", ticker)].iloc[-1])
                volume = int(df[("Volume", ticker)].iloc[-1])

                if pd.isna(close) or pd.isna(open_):
                    continue

                change = close - open_
                change_percent = ((close - open_) / open_) * 100.0 if open_ != 0.0 else 0.0

                prices[ticker.upper()] = {
                    "price": close,
                    "open": open_,
                    "high": high,
                    "low": low,
                    "volume": volume,
                    "change": change,
                    "change_percent": change_percent,
                }
            except (KeyError, IndexError):
                continue
    else:
        ticker = tickers[0].upper()
        try:
            close = float(df["Close"].iloc[-1])
            open_ = float(df["Open"].iloc[-1])
            high = float(df["High"].iloc[-1])
            low = float(df["Low"].iloc[-1])
            volume = int(df["Volume"].iloc[-1])

            if not pd.isna(close) and not pd.isna(open_):
                change = close - open_
                change_percent = ((close - open_) / open_) * 100.0 if open_ != 0.0 else 0.0

                prices[ticker] = {
                    "price": close,
                    "open": open_,
                    "high": high,
                    "low": low,
                    "volume": volume,
                    "change": change,
                    "change_percent": change_percent,
                }
        except (KeyError, IndexError):
            pass

    return prices


def push_prices_to_redis(redis_client: RedisClient, prices: dict[str, dict[str, Any]]) -> int:
    return redis_client.push_market_prices(prices)


def run_market_update(redis_client: RedisClient, tickers: list[str]) -> int:
    prices = fetch_batch_prices(tickers)
    return push_prices_to_redis(redis_client, prices)
