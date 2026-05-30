"""Daily sync job — downloads OHLCV, computes TA/FA, writes to Turso."""

from __future__ import annotations

import datetime
from typing import Any

import pandas as pd
import yfinance as yf

from worker.core.technical_analysis import run_all_technicals, MIN_ROWS_FULL
from worker.core.fundamental_analysis import run_fundamental_analysis
from worker.db.repositories import HistoricalMetricsRepository


def compute_ticker_metrics(
    df: pd.DataFrame,
    info: dict[str, Any],
) -> dict[str, Any]:
    technicals: dict[str, Any] = {}
    if len(df) >= MIN_ROWS_FULL:
        technicals = run_all_technicals(df)

    sector = info.get("sector")
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    eps = info.get("trailingEps")
    book_value = info.get("bookValue")
    fcf = info.get("freeCashflow")
    debt_to_equity = info.get("debtToEquity")
    revenue = info.get("totalRevenue")
    net_income = info.get("netIncomeToCommon")

    fundamentals = run_fundamental_analysis(
        sector=sector,
        price=float(price) if price is not None else None,
        eps=float(eps) if eps is not None else None,
        book_value=float(book_value) if book_value is not None else None,
        free_cash_flow=float(fcf) if fcf is not None else None,
    )

    return {
        **technicals,
        **fundamentals,
        "book_value": float(book_value) if book_value is not None else None,
        "eps": float(eps) if eps is not None else None,
        "debt_to_equity": float(debt_to_equity) if debt_to_equity is not None else None,
        "revenue": float(revenue) if revenue is not None else None,
        "net_income": float(net_income) if net_income is not None else None,
    }


def sync_market_metrics(
    tickers: list[str],
    repo: HistoricalMetricsRepository,
    reference_date: datetime.date | None = None,
) -> dict[str, Any]:
    today = (reference_date or datetime.date.today()).isoformat()
    synced: list[str] = []
    skipped: list[str] = []

    for ticker in tickers:
        try:
            df: pd.DataFrame = yf.download(ticker, period="1y", progress=False)
            if df.empty or len(df) < 2:
                skipped.append(ticker)
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.droplevel(1)

            info = yf.Ticker(ticker).info or {}
            metrics = compute_ticker_metrics(df, info)
            repo.upsert_full(ticker, today, metrics)
            synced.append(ticker)
        except Exception:
            skipped.append(ticker)

    return {"synced": synced, "skipped": skipped, "date": today}
