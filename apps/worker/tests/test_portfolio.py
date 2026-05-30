import datetime
from typing import Any

import pytest

from worker.core.financial_math import (
    calculate_cagr,
    calculate_real_return,
)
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
INFLATION_RATE = 0.05


@pytest.fixture()
def basic_service():
    transactions = {
        1: [
            {
                "ticker": "AAPL",
                "transaction_type": "BUY",
                "quantity": 10.0,
                "price": 150.0,
                "commission": 9.99,
                "transaction_date": "2024-01-15",
            },
            {
                "ticker": "AAPL",
                "transaction_type": "BUY",
                "quantity": 5.0,
                "price": 160.0,
                "commission": 4.99,
                "transaction_date": "2024-06-15",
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

    tx_provider = MockTransactionProvider(transactions)
    price_provider = MockPriceProvider(prices)
    return PortfolioService(tx_provider, price_provider)


@pytest.fixture()
def service_with_sells():
    transactions = {
        2: [
            {
                "ticker": "TSLA",
                "transaction_type": "BUY",
                "quantity": 10.0,
                "price": 200.0,
                "commission": 5.0,
                "transaction_date": "2024-01-01",
            },
            {
                "ticker": "TSLA",
                "transaction_type": "SELL",
                "quantity": 10.0,
                "price": 250.0,
                "commission": 5.0,
                "transaction_date": "2024-06-01",
            },
            {
                "ticker": "GOOGL",
                "transaction_type": "BUY",
                "quantity": 20.0,
                "price": 140.0,
                "commission": 10.0,
                "transaction_date": "2024-02-01",
            },
            {
                "ticker": "GOOGL",
                "transaction_type": "SELL",
                "quantity": 5.0,
                "price": 160.0,
                "commission": 5.0,
                "transaction_date": "2024-08-01",
            },
        ],
    }

    prices = {"TSLA": 260.0, "GOOGL": 170.0}

    tx_provider = MockTransactionProvider(transactions)
    price_provider = MockPriceProvider(prices)
    return PortfolioService(tx_provider, price_provider)


@pytest.fixture()
def service_missing_price():
    transactions = {
        3: [
            {
                "ticker": "NVDA",
                "transaction_type": "BUY",
                "quantity": 5.0,
                "price": 500.0,
                "commission": 7.50,
                "transaction_date": "2024-04-01",
            },
        ],
    }

    tx_provider = MockTransactionProvider(transactions)
    price_provider = MockPriceProvider({})
    return PortfolioService(tx_provider, price_provider)


class TestActivePositionsReport:
    def test_aapl_dca_and_breakeven(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, inflation_rate=INFLATION_RATE, reference_date=REFERENCE_DATE
        )
        aapl = next(p for p in report if p["ticker"] == "AAPL")

        expected_dca = (10.0 * 150.0 + 5.0 * 160.0) / 15.0
        assert aapl["avg_cost_basis"] == pytest.approx(expected_dca, rel=1e-12)
        assert aapl["total_shares"] == 15.0

        expected_cost_basis = expected_dca * 15.0
        total_commissions = 9.99 + 4.99
        expected_breakeven = (expected_cost_basis + total_commissions) / 15.0
        assert aapl["breakeven_price"] == pytest.approx(expected_breakeven, rel=1e-12)

    def test_aapl_roi(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, inflation_rate=INFLATION_RATE, reference_date=REFERENCE_DATE
        )
        aapl = next(p for p in report if p["ticker"] == "AAPL")

        cost_basis = 2300.0
        current_value = 15.0 * 175.0
        expected_abs = current_value - cost_basis
        expected_pct = (expected_abs / cost_basis) * 100.0

        assert aapl["roi_absolute"] == pytest.approx(expected_abs, rel=1e-12)
        assert aapl["roi_percent"] == pytest.approx(expected_pct, rel=1e-12)
        assert aapl["current_value"] == pytest.approx(current_value, rel=1e-12)

    def test_aapl_cagr(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, inflation_rate=INFLATION_RATE, reference_date=REFERENCE_DATE
        )
        aapl = next(p for p in report if p["ticker"] == "AAPL")

        holding_days = (REFERENCE_DATE - datetime.date(2024, 1, 15)).days
        assert aapl["holding_days"] == holding_days

        expected_cagr = calculate_cagr(2300.0, 2625.0, holding_days)
        assert aapl["cagr"] == pytest.approx(expected_cagr, rel=1e-12)

    def test_aapl_real_roi(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, inflation_rate=INFLATION_RATE, reference_date=REFERENCE_DATE
        )
        aapl = next(p for p in report if p["ticker"] == "AAPL")

        nominal_decimal = aapl["roi_percent"] / 100.0
        expected_real = calculate_real_return(nominal_decimal, INFLATION_RATE)
        assert aapl["real_roi_percent"] == pytest.approx(
            expected_real * 100.0, rel=1e-12
        )

    def test_msft_single_lot(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, inflation_rate=0.0, reference_date=REFERENCE_DATE
        )
        msft = next(p for p in report if p["ticker"] == "MSFT")

        assert msft["avg_cost_basis"] == 380.0
        assert msft["total_shares"] == 20.0
        assert msft["cost_basis"] == pytest.approx(7600.0, rel=1e-12)
        assert msft["breakeven_price"] == pytest.approx(
            (7600.0 + 12.50) / 20.0, rel=1e-12
        )
        assert msft["current_value"] == pytest.approx(8400.0, rel=1e-12)
        assert msft["roi_absolute"] == pytest.approx(800.0, rel=1e-12)
        assert msft["roi_percent"] == pytest.approx(
            (800.0 / 7600.0) * 100.0, rel=1e-12
        )


class TestClosedAndMissingPositions:
    def test_closed_position_excluded(self, service_with_sells):
        report = service_with_sells.generate_active_positions_report(
            2, reference_date=REFERENCE_DATE
        )
        tickers = [p["ticker"] for p in report]
        assert "TSLA" not in tickers

    def test_partial_sell_included(self, service_with_sells):
        report = service_with_sells.generate_active_positions_report(
            2, reference_date=REFERENCE_DATE
        )
        googl = next(p for p in report if p["ticker"] == "GOOGL")

        assert googl["total_shares"] == 15.0
        assert googl["avg_cost_basis"] == 140.0

        expected_cost_basis = 140.0 * 15.0
        total_commissions = 10.0 + 5.0
        expected_breakeven = (expected_cost_basis + total_commissions) / 15.0
        assert googl["breakeven_price"] == pytest.approx(expected_breakeven, rel=1e-12)

        assert googl["current_value"] == pytest.approx(15.0 * 170.0, rel=1e-12)
        assert googl["roi_absolute"] == pytest.approx(
            15.0 * 170.0 - expected_cost_basis, rel=1e-12
        )

    def test_missing_price_excluded(self, service_missing_price):
        report = service_missing_price.generate_active_positions_report(
            3, reference_date=REFERENCE_DATE
        )
        assert len(report) == 0

    def test_empty_portfolio(self, basic_service):
        report = basic_service.generate_active_positions_report(
            999, reference_date=REFERENCE_DATE
        )
        assert report == []


class TestReportIntegrity:
    def test_all_required_fields_present(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, reference_date=REFERENCE_DATE
        )
        required_fields = {
            "ticker",
            "total_shares",
            "avg_cost_basis",
            "breakeven_price",
            "current_price",
            "current_value",
            "cost_basis",
            "roi_percent",
            "roi_absolute",
            "cagr",
            "real_roi_percent",
            "holding_days",
            "inflation_rate",
        }
        for position in report:
            assert required_fields.issubset(position.keys())

    def test_report_returns_all_active_positions(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, reference_date=REFERENCE_DATE
        )
        tickers = {p["ticker"] for p in report}
        assert tickers == {"AAPL", "MSFT"}

    def test_zero_inflation_real_equals_nominal(self, basic_service):
        report = basic_service.generate_active_positions_report(
            1, inflation_rate=0.0, reference_date=REFERENCE_DATE
        )
        for position in report:
            assert position["real_roi_percent"] == pytest.approx(
                position["roi_percent"], rel=1e-12
            )
