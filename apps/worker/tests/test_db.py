import sqlite3

import pytest

from worker.db.connection import Database
from worker.db.repositories import (
    UserRepository,
    PortfolioRepository,
    TransactionRepository,
    HistoricalMetricsRepository,
)


@pytest.fixture()
def db():
    database = Database(":memory:")
    database.connect().migrate()
    yield database
    database.close()


@pytest.fixture()
def users(db):
    return UserRepository(db)


@pytest.fixture()
def portfolios(db):
    return PortfolioRepository(db)


@pytest.fixture()
def transactions(db):
    return TransactionRepository(db)


@pytest.fixture()
def metrics(db):
    return HistoricalMetricsRepository(db)


class TestUserRepository:
    def test_create_user(self, users):
        user = users.create("john@example.com", "John Doe")
        assert user["id"] == 1
        assert user["email"] == "john@example.com"
        assert user["name"] == "John Doe"
        assert user["created_at"] is not None

    def test_get_user_by_id(self, users):
        created = users.create("jane@example.com", "Jane Doe")
        found = users.get_by_id(created["id"])
        assert found is not None
        assert found["email"] == "jane@example.com"

    def test_get_user_by_email(self, users):
        users.create("lookup@example.com", "Lookup User")
        found = users.get_by_email("lookup@example.com")
        assert found is not None
        assert found["name"] == "Lookup User"

    def test_get_nonexistent_user_returns_none(self, users):
        assert users.get_by_id(999) is None
        assert users.get_by_email("ghost@example.com") is None

    def test_duplicate_email_raises(self, users):
        users.create("dup@example.com", "First")
        with pytest.raises(sqlite3.IntegrityError):
            users.create("dup@example.com", "Second")


class TestPortfolioRepository:
    def test_create_portfolio(self, users, portfolios):
        user = users.create("investor@example.com", "Investor")
        portfolio = portfolios.create(user["id"], "Tech Growth", "Tech-heavy portfolio")
        assert portfolio["id"] == 1
        assert portfolio["user_id"] == user["id"]
        assert portfolio["name"] == "Tech Growth"
        assert portfolio["currency"] == "USD"

    def test_create_portfolio_custom_currency(self, users, portfolios):
        user = users.create("mxn@example.com", "MXN Investor")
        portfolio = portfolios.create(user["id"], "MXN Portfolio", currency="MXN")
        assert portfolio["currency"] == "MXN"

    def test_get_portfolios_by_user(self, users, portfolios):
        user = users.create("multi@example.com", "Multi")
        portfolios.create(user["id"], "Portfolio A")
        portfolios.create(user["id"], "Portfolio B")
        results = portfolios.get_by_user_id(user["id"])
        assert len(results) == 2

    def test_foreign_key_constraint_rejects_invalid_user(self, portfolios):
        with pytest.raises(sqlite3.IntegrityError):
            portfolios.create(9999, "Orphan Portfolio")


class TestTransactionRepository:
    def test_create_transaction_with_float_precision(self, users, portfolios, transactions):
        user = users.create("precision@example.com", "Precision")
        portfolio = portfolios.create(user["id"], "Precision Portfolio")

        quantity = 150.7500
        price = 483.2175
        commission = 4.9950

        txn = transactions.create(
            portfolio_id=portfolio["id"],
            ticker="AAPL",
            transaction_type="BUY",
            quantity=quantity,
            price=price,
            commission=commission,
            currency="USD",
            transaction_date="2024-01-15",
        )

        assert txn["ticker"] == "AAPL"
        assert txn["quantity"] == quantity
        assert txn["price"] == price
        assert txn["commission"] == commission
        assert txn["total_amount"] == pytest.approx(quantity * price, rel=1e-9)
        assert txn["total_amount"] == pytest.approx(72845.038125, rel=1e-9)

    def test_total_amount_preserves_intermediate_precision(self, users, portfolios, transactions):
        user = users.create("math@example.com", "Math")
        portfolio = portfolios.create(user["id"], "Math Portfolio")

        txn = transactions.create(
            portfolio_id=portfolio["id"],
            ticker="MSFT",
            transaction_type="BUY",
            quantity=33.3333,
            price=412.5678,
            transaction_date="2024-03-01",
        )

        expected_total = 33.3333 * 412.5678
        assert txn["total_amount"] == pytest.approx(expected_total, rel=1e-12)

    def test_get_transactions_by_portfolio(self, users, portfolios, transactions):
        user = users.create("multi_tx@example.com", "Multi TX")
        portfolio = portfolios.create(user["id"], "Active Portfolio")

        transactions.create(
            portfolio_id=portfolio["id"],
            ticker="AAPL",
            transaction_type="BUY",
            quantity=10,
            price=150.00,
            transaction_date="2024-01-01",
        )
        transactions.create(
            portfolio_id=portfolio["id"],
            ticker="GOOGL",
            transaction_type="BUY",
            quantity=5,
            price=2800.50,
            transaction_date="2024-01-02",
        )

        results = transactions.get_by_portfolio_id(portfolio["id"])
        assert len(results) == 2
        assert results[0]["ticker"] == "AAPL"
        assert results[1]["ticker"] == "GOOGL"

    def test_get_transactions_by_ticker(self, users, portfolios, transactions):
        user = users.create("ticker@example.com", "Ticker")
        p1 = portfolios.create(user["id"], "P1")
        p2 = portfolios.create(user["id"], "P2")

        transactions.create(
            portfolio_id=p1["id"],
            ticker="tsla",
            transaction_type="BUY",
            quantity=20,
            price=250.00,
            transaction_date="2024-02-01",
        )
        transactions.create(
            portfolio_id=p2["id"],
            ticker="TSLA",
            transaction_type="BUY",
            quantity=10,
            price=260.00,
            transaction_date="2024-02-15",
        )

        results = transactions.get_by_ticker("TSLA")
        assert len(results) == 2

    def test_invalid_transaction_type_raises(self, users, portfolios, transactions):
        user = users.create("bad_type@example.com", "Bad Type")
        portfolio = portfolios.create(user["id"], "Bad Portfolio")

        with pytest.raises(sqlite3.IntegrityError):
            transactions.create(
                portfolio_id=portfolio["id"],
                ticker="AAPL",
                transaction_type="HOLD",
                quantity=10,
                price=150.00,
                transaction_date="2024-01-01",
            )

    def test_foreign_key_constraint_rejects_invalid_portfolio(self, transactions):
        with pytest.raises(sqlite3.IntegrityError):
            transactions.create(
                portfolio_id=9999,
                ticker="AAPL",
                transaction_type="BUY",
                quantity=10,
                price=150.00,
                transaction_date="2024-01-01",
            )


class TestPortfolioWithTransactions:
    def test_get_portfolio_with_transactions_join(self, users, portfolios, transactions):
        user = users.create("joined@example.com", "Joined")
        portfolio = portfolios.create(user["id"], "Join Test Portfolio", "Testing joins")

        transactions.create(
            portfolio_id=portfolio["id"],
            ticker="NVDA",
            transaction_type="BUY",
            quantity=25.5,
            price=875.4321,
            commission=9.99,
            currency="USD",
            transaction_date="2024-06-01",
            notes="Initial NVDA position",
        )
        transactions.create(
            portfolio_id=portfolio["id"],
            ticker="AMZN",
            transaction_type="BUY",
            quantity=100,
            price=185.75,
            transaction_date="2024-06-15",
        )

        result = portfolios.get_with_transactions(portfolio["id"])

        assert result is not None
        assert result["name"] == "Join Test Portfolio"
        assert result["user_id"] == user["id"]
        assert len(result["transactions"]) == 2

        nvda_txn = result["transactions"][0]
        assert nvda_txn["ticker"] == "NVDA"
        assert nvda_txn["quantity"] == 25.5
        assert nvda_txn["price"] == 875.4321
        assert nvda_txn["commission"] == 9.99
        assert nvda_txn["notes"] == "Initial NVDA position"
        assert nvda_txn["total_amount"] == pytest.approx(25.5 * 875.4321, rel=1e-9)

        amzn_txn = result["transactions"][1]
        assert amzn_txn["ticker"] == "AMZN"
        assert amzn_txn["quantity"] == 100
        assert amzn_txn["total_amount"] == pytest.approx(18575.00, rel=1e-9)

    def test_get_nonexistent_portfolio_returns_none(self, portfolios):
        assert portfolios.get_with_transactions(9999) is None

    def test_portfolio_with_no_transactions(self, users, portfolios):
        user = users.create("empty@example.com", "Empty")
        portfolio = portfolios.create(user["id"], "Empty Portfolio")
        result = portfolios.get_with_transactions(portfolio["id"])
        assert result is not None
        assert result["transactions"] == []


class TestHistoricalMetricsRepository:
    def test_upsert_metrics(self, metrics):
        row = metrics.upsert(
            ticker="AAPL",
            metric_date="2024-06-30",
            period_type="quarterly",
            pe_ratio=29.45,
            debt_to_equity=1.87,
            dcf_value=198.32,
            graham_value=142.67,
            eps=6.42,
        )
        assert row["ticker"] == "AAPL"
        assert row["pe_ratio"] == 29.45
        assert row["dcf_value"] == 198.32

    def test_upsert_updates_existing(self, metrics):
        metrics.upsert(
            ticker="MSFT",
            metric_date="2024-06-30",
            period_type="quarterly",
            pe_ratio=35.0,
        )
        updated = metrics.upsert(
            ticker="MSFT",
            metric_date="2024-06-30",
            period_type="quarterly",
            pe_ratio=36.5,
            eps=11.50,
        )
        assert updated["pe_ratio"] == 36.5
        assert updated["eps"] == 11.50

        results = metrics.get_by_ticker("MSFT", period_type="quarterly")
        assert len(results) == 1

    def test_get_by_ticker_filters_period(self, metrics):
        metrics.upsert("AAPL", "2024-06-30", "quarterly", pe_ratio=29.0)
        metrics.upsert("AAPL", "2024-07-01", "daily", pe_ratio=28.5)

        quarterly = metrics.get_by_ticker("AAPL", period_type="quarterly")
        assert len(quarterly) == 1

        all_periods = metrics.get_by_ticker("AAPL")
        assert len(all_periods) == 2


class TestDatabaseConnection:
    def test_context_manager(self):
        with Database(":memory:") as db:
            db.migrate()
            user_repo = UserRepository(db)
            user = user_repo.create("ctx@example.com", "Context")
            assert user["id"] == 1

    def test_connection_required(self):
        db = Database(":memory:")
        with pytest.raises(RuntimeError, match="not connected"):
            _ = db.connection
