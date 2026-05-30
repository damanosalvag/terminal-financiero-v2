"""Financial Terminal — Background Worker Entrypoint.

Manages two scheduling tiers:
  HIGH-FREQUENCY  (every 2 min)  → Redis live price sync
  LOW-FREQUENCY   (daily 16:30)  → Turso portfolio + metrics sync

The ``while True`` loop at the bottom is the keep-alive mechanism.
``schedule.run_pending()`` fires any due jobs, then ``time.sleep(1)``
yields the CPU for one second before the next check.  The process
never exits unless killed by the orchestrator (Render / Docker).
"""

import logging
import os
import time

import schedule

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("worker")


def job_market_data_sync() -> None:
    from worker.market_data_worker import fetch_batch_prices, push_prices_to_redis
    from worker.redis_client import RedisClient

    log.info("START  high-freq market data sync")
    try:
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
        rc = RedisClient(url=redis_url)

        from worker.lib.tickers import WATCHLIST
        prices = fetch_batch_prices(WATCHLIST)
        count = push_prices_to_redis(rc, prices)
        log.info("DONE   market data sync — %d tickers pushed to Redis", count)
    except Exception:
        log.exception("FAIL   market data sync")


def job_daily_turso_sync() -> None:
    log.info("START  daily Turso sync (portfolio + metrics)")
    try:
        _sync_portfolios()
        _sync_market_metrics()
        log.info("DONE   daily Turso sync completed")
    except Exception:
        log.exception("FAIL   daily Turso sync")


def _sync_portfolios() -> None:
    from worker.db.connection import Database
    from worker.db.repositories import (
        ActivePositionsRepository,
        PortfolioRepository,
        TransactionRepository,
        UserRepository,
    )
    from worker.jobs.sync_portfolio import sync_portfolio_positions
    from worker.redis_client import RedisClient
    from worker.services.portfolio_service import PortfolioService

    db_url = os.environ.get("TURSO_DATABASE_URL", "file:local.db")
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")

    db = Database(db_url)
    db.connect().migrate()
    rc = RedisClient(url=redis_url)

    class TxProvider:
        def __init__(self, repo: TransactionRepository) -> None:
            self._repo = repo

        def get_transactions(self, portfolio_id: int):  # noqa: ANN201
            return self._repo.get_by_portfolio_id(portfolio_id)

    class PriceProvider:
        def __init__(self, client: RedisClient) -> None:
            self._rc = client

        def get_price(self, ticker: str):  # noqa: ANN201
            data = self._rc.get_market_price(ticker)
            return data["price"] if data else None

    tx_repo = TransactionRepository(db)
    snapshots_repo = ActivePositionsRepository(db)
    portfolio_repo = PortfolioRepository(db)
    user_repo = UserRepository(db)

    users = user_repo.get_by_id(1)
    if not users:
        log.info("  No users found — skipping portfolio sync")
        db.close()
        return

    portfolios = portfolio_repo.get_by_user_id(1)
    service = PortfolioService(TxProvider(tx_repo), PriceProvider(rc))

    for portfolio in portfolios:
        result = sync_portfolio_positions(portfolio["id"], service, snapshots_repo)
        log.info("  portfolio %d — %d positions synced", portfolio["id"], result["positions_synced"])

    db.close()


def _sync_market_metrics() -> None:
    from worker.db.connection import Database
    from worker.db.repositories import HistoricalMetricsRepository
    from worker.jobs.sync_market_metrics import sync_market_metrics

    db_url = os.environ.get("TURSO_DATABASE_URL", "file:local.db")
    db = Database(db_url)
    db.connect().migrate()

    repo = HistoricalMetricsRepository(db)

    from worker.lib.tickers import WATCHLIST
    result = sync_market_metrics(WATCHLIST, repo)
    log.info("  metrics sync — %d synced, %d skipped", len(result["synced"]), len(result["skipped"]))

    db.close()


def main() -> None:
    log.info("Financial Terminal Worker starting")
    log.info("  High-frequency sync: every 2 minutes")
    log.info("  Daily Turso sync:    16:30 ET (after market close)")

    schedule.every(2).minutes.do(job_market_data_sync)
    schedule.every().day.at("16:30").do(job_daily_turso_sync)

    job_market_data_sync()

    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    main()
