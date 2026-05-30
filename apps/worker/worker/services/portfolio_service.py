"""Portfolio Service — Active Positions Report Orchestrator.

Fetches transactions (Turso) and live prices (Redis) through injected
providers, groups by ticker, and applies every RED LINE formula from
``worker.core.financial_math`` to produce a consolidated report.
"""

from __future__ import annotations

import datetime
from collections import defaultdict
from typing import Any, Protocol

from worker.core.financial_math import (
    calculate_breakeven,
    calculate_cagr,
    calculate_dca,
    calculate_real_return,
    calculate_roi,
)


class TransactionProvider(Protocol):
    def get_transactions(self, portfolio_id: int) -> list[dict[str, Any]]: ...


class PriceProvider(Protocol):
    def get_price(self, ticker: str) -> float | None: ...


class PortfolioService:
    def __init__(
        self,
        tx_provider: TransactionProvider,
        price_provider: PriceProvider,
    ) -> None:
        self._tx = tx_provider
        self._prices = price_provider

    def generate_active_positions_report(
        self,
        portfolio_id: int,
        inflation_rate: float = 0.0,
        reference_date: datetime.date | None = None,
    ) -> list[dict[str, Any]]:
        today = reference_date or datetime.date.today()

        transactions = self._tx.get_transactions(portfolio_id)
        grouped = self._group_by_ticker(transactions)

        report: list[dict[str, Any]] = []

        for ticker, txns in grouped.items():
            position = self._build_position(ticker, txns, today, inflation_rate)
            if position is not None:
                report.append(position)

        return report

    @staticmethod
    def _group_by_ticker(
        transactions: list[dict[str, Any]],
    ) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for txn in transactions:
            grouped[txn["ticker"].upper()].append(txn)
        return dict(grouped)

    def _build_position(
        self,
        ticker: str,
        txns: list[dict[str, Any]],
        today: datetime.date,
        inflation_rate: float,
    ) -> dict[str, Any] | None:
        buy_lots: list[tuple[float, float]] = []
        total_buy_shares: float = 0.0
        total_buy_cost: float = 0.0
        total_sell_shares: float = 0.0
        total_commissions: float = 0.0
        earliest_buy_date: datetime.date | None = None

        for txn in txns:
            quantity: float = float(txn["quantity"])
            price: float = float(txn["price"])
            commission: float = float(txn.get("commission", 0.0))
            total_commissions += commission

            raw_date = txn["transaction_date"]
            if isinstance(raw_date, str):
                txn_date = datetime.date.fromisoformat(raw_date)
            else:
                txn_date = raw_date

            if txn["transaction_type"] == "BUY":
                lot_cost: float = quantity * price
                buy_lots.append((quantity, price))
                total_buy_shares += quantity
                total_buy_cost += lot_cost

                if earliest_buy_date is None or txn_date < earliest_buy_date:
                    earliest_buy_date = txn_date
            elif txn["transaction_type"] == "SELL":
                total_sell_shares += quantity

        remaining_shares: float = total_buy_shares - total_sell_shares

        if remaining_shares <= 0.0 or not buy_lots:
            return None

        avg_cost_basis: float = calculate_dca(buy_lots)
        cost_basis: float = avg_cost_basis * remaining_shares
        breakeven_price: float = calculate_breakeven(
            cost_basis, total_commissions, remaining_shares
        )

        current_price = self._prices.get_price(ticker)
        if current_price is None:
            return None

        current_value: float = remaining_shares * current_price
        roi_percent, roi_absolute = calculate_roi(current_value, cost_basis)

        holding_days: int = (today - earliest_buy_date).days  # type: ignore[operator]
        cagr: float | None = None
        if holding_days > 0:
            cagr = calculate_cagr(cost_basis, current_value, holding_days)

        nominal_return_decimal: float = roi_percent / 100.0
        real_return: float = calculate_real_return(
            nominal_return_decimal, inflation_rate
        )

        return {
            "ticker": ticker,
            "total_shares": remaining_shares,
            "avg_cost_basis": avg_cost_basis,
            "breakeven_price": breakeven_price,
            "current_price": current_price,
            "current_value": current_value,
            "cost_basis": cost_basis,
            "roi_percent": roi_percent,
            "roi_absolute": roi_absolute,
            "cagr": cagr,
            "real_roi_percent": real_return * 100.0,
            "holding_days": holding_days,
            "inflation_rate": inflation_rate,
        }
