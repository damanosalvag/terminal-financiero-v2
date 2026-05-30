import datetime
from typing import Any

import pytest

from worker.db.connection import Database
from worker.db.repositories import (
    ActivePositionsRepository,
    PortfolioRepository,
    UserRepository,
)
from worker.jobs.sync_portfolio import sync_portfolio_positions
from worker.services.portfolio_service import PortfolioService


class MockTransactionProvider:
    def __init__(self, data: dict[int, list[dict[str, Any]]]) -> None:
        self._data = data

    def get_transactions(self, portfolio_id: int) -> list[dict[str, Any]]:
        return self._data.get(portfolio_id, [])


class MockPriceProvider:
    def __init__(self, prices: dict[str, float]) -> None:
        self._prices = prices

    def get_price(self, ticker: str) -> float | None:
        return self._prices.get(ticker)


REFERENCE_DATE = datetime.date(2025, 1, 15)


@pytest.fixture()
def db():
    database = Database(":memory:")
    database.connect().migrate()
    yield database
    database.close()


@pytest.fixture()
def portfolio_id(db):
    user = UserRepository(db).create("sync@test.com", "Sync Tester")
    portfolio = PortfolioRepository(db).create(user["id"], "Sync Portfolio")
    return portfolio["id"]


@pytest.fixture()
def snapshots_repo(db):
    return ActivePositionsRepository(db)


def _build_service(transactions, prices):
    return PortfolioService(
        MockTransactionProvider(transactions),
        MockPriceProvider(prices),
    )


class TestSyncPortfolioPositions:
    def test_syncs_two_positions(self, portfolio_id, snapshots_repo):
        transactions = {
            portfolio_id: [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "quantity": 10.0,
                    "price": 150.0,
                    "commission": 9.99,
                    "transaction_date": "2024-01-15",
                },
                {
                    "ticker": "MSFT",
                    "transaction_type": "BUY",
                    "quantity": 20.0,
                    "price": 380.0,
                    "commission": 12.50,
                    "transaction_date": "2024-03-01",
                },
            ],
        }
        prices = {"AAPL": 175.0, "MSFT": 420.0}
        service = _build_service(transactions, prices)

        result = sync_portfolio_positions(
            portfolio_id, service, snapshots_repo, reference_date=REFERENCE_DATE
        )

        assert result["positions_synced"] == 2
        assert set(result["tickers"]) == {"AAPL", "MSFT"}

    def test_data_persisted_to_database(self, portfolio_id, snapshots_repo):
        transactions = {
            portfolio_id: [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "quantity": 10.0,
                    "price": 150.0,
                    "commission": 0.0,
                    "transaction_date": "2024-01-15",
                },
            ],
        }
        prices = {"AAPL": 175.0}
        service = _build_service(transactions, prices)

        sync_portfolio_positions(
            portfolio_id, service, snapshots_repo, reference_date=REFERENCE_DATE
        )

        rows = snapshots_repo.get_by_portfolio(portfolio_id)
        assert len(rows) == 1

        aapl = rows[0]
        assert aapl["ticker"] == "AAPL"
        assert aapl["total_shares"] == 10.0
        assert aapl["avg_cost_basis"] == 150.0
        assert aapl["current_price"] == 175.0
        assert aapl["roi_percent"] == pytest.approx(
            ((1750.0 - 1500.0) / 1500.0) * 100.0, rel=1e-9
        )

    def test_upsert_updates_existing(self, portfolio_id, snapshots_repo):
        transactions = {
            portfolio_id: [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "quantity": 10.0,
                    "price": 150.0,
                    "commission": 0.0,
                    "transaction_date": "2024-01-15",
                },
            ],
        }

        service_v1 = _build_service(transactions, {"AAPL": 175.0})
        sync_portfolio_positions(
            portfolio_id, service_v1, snapshots_repo, reference_date=REFERENCE_DATE
        )

        service_v2 = _build_service(transactions, {"AAPL": 200.0})
        sync_portfolio_positions(
            portfolio_id, service_v2, snapshots_repo, reference_date=REFERENCE_DATE
        )

        rows = snapshots_repo.get_by_portfolio(portfolio_id)
        assert len(rows) == 1
        assert rows[0]["current_price"] == 200.0

    def test_stale_positions_deleted(self, portfolio_id, snapshots_repo):
        full_transactions = {
            portfolio_id: [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "quantity": 10.0,
                    "price": 150.0,
                    "commission": 0.0,
                    "transaction_date": "2024-01-15",
                },
                {
                    "ticker": "MSFT",
                    "transaction_type": "BUY",
                    "quantity": 5.0,
                    "price": 380.0,
                    "commission": 0.0,
                    "transaction_date": "2024-03-01",
                },
            ],
        }

        service_v1 = _build_service(
            full_transactions, {"AAPL": 175.0, "MSFT": 420.0}
        )
        sync_portfolio_positions(
            portfolio_id, service_v1, snapshots_repo, reference_date=REFERENCE_DATE
        )
        assert len(snapshots_repo.get_by_portfolio(portfolio_id)) == 2

        sold_transactions = {
            portfolio_id: [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "quantity": 10.0,
                    "price": 150.0,
                    "commission": 0.0,
                    "transaction_date": "2024-01-15",
                },
                {
                    "ticker": "MSFT",
                    "transaction_type": "BUY",
                    "quantity": 5.0,
                    "price": 380.0,
                    "commission": 0.0,
                    "transaction_date": "2024-03-01",
                },
                {
                    "ticker": "MSFT",
                    "transaction_type": "SELL",
                    "quantity": 5.0,
                    "price": 420.0,
                    "commission": 0.0,
                    "transaction_date": "2025-01-10",
                },
            ],
        }

        service_v2 = _build_service(sold_transactions, {"AAPL": 175.0, "MSFT": 420.0})
        result = sync_portfolio_positions(
            portfolio_id, service_v2, snapshots_repo, reference_date=REFERENCE_DATE
        )

        assert result["stale_deleted"] == 1
        rows = snapshots_repo.get_by_portfolio(portfolio_id)
        assert len(rows) == 1
        assert rows[0]["ticker"] == "AAPL"

    def test_empty_portfolio_clears_all(self, portfolio_id, snapshots_repo):
        transactions = {
            portfolio_id: [
                {
                    "ticker": "AAPL",
                    "transaction_type": "BUY",
                    "quantity": 10.0,
                    "price": 150.0,
                    "commission": 0.0,
                    "transaction_date": "2024-01-15",
                },
            ],
        }
        service_v1 = _build_service(transactions, {"AAPL": 175.0})
        sync_portfolio_positions(
            portfolio_id, service_v1, snapshots_repo, reference_date=REFERENCE_DATE
        )
        assert len(snapshots_repo.get_by_portfolio(portfolio_id)) == 1

        service_v2 = _build_service({}, {})
        result = sync_portfolio_positions(
            portfolio_id, service_v2, snapshots_repo, reference_date=REFERENCE_DATE
        )

        assert result["positions_synced"] == 0
        assert result["stale_deleted"] == 1
        assert len(snapshots_repo.get_by_portfolio(portfolio_id)) == 0
