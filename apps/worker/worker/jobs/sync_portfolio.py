"""Sync job — materialises active-position calculations into Turso.

Calls ``PortfolioService.generate_active_positions_report`` and upserts
every position into ``active_positions_snapshots``.  Stale rows (tickers
the user no longer holds) are purged so Next.js always reads a clean,
pre-calculated snapshot with zero math on the frontend.
"""

from __future__ import annotations

import datetime
from typing import Any

from worker.db.repositories import ActivePositionsRepository
from worker.services.portfolio_service import PortfolioService


def sync_portfolio_positions(
    portfolio_id: int,
    service: PortfolioService,
    repo: ActivePositionsRepository,
    inflation_rate: float = 0.0,
    reference_date: datetime.date | None = None,
) -> dict[str, Any]:
    report = service.generate_active_positions_report(
        portfolio_id,
        inflation_rate=inflation_rate,
        reference_date=reference_date,
    )

    upserted: list[dict[str, Any]] = []
    active_tickers: list[str] = []

    for position in report:
        row = repo.upsert(portfolio_id, position)
        upserted.append(row)
        active_tickers.append(position["ticker"])

    stale_deleted = repo.delete_stale(portfolio_id, active_tickers)

    return {
        "portfolio_id": portfolio_id,
        "positions_synced": len(upserted),
        "stale_deleted": stale_deleted,
        "tickers": active_tickers,
    }
