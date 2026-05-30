from __future__ import annotations

from typing import Any

from worker.db.connection import Database


def _row_to_dict(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def _rows_to_list(rows: list[Any]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


class UserRepository:
    def __init__(self, db: Database) -> None:
        self._conn = db.connection

    def create(self, email: str, name: str) -> dict[str, Any]:
        cursor = self._conn.execute(
            "INSERT INTO users (email, name) VALUES (?, ?) RETURNING *",
            (email, name),
        )
        row = dict(cursor.fetchone())
        self._conn.commit()
        return row

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        cursor = self._conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return _row_to_dict(cursor.fetchone())

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        cursor = self._conn.execute("SELECT * FROM users WHERE email = ?", (email,))
        return _row_to_dict(cursor.fetchone())


class PortfolioRepository:
    def __init__(self, db: Database) -> None:
        self._conn = db.connection

    def create(
        self,
        user_id: int,
        name: str,
        description: str | None = None,
        currency: str = "USD",
    ) -> dict[str, Any]:
        cursor = self._conn.execute(
            """INSERT INTO portfolios (user_id, name, description, currency)
               VALUES (?, ?, ?, ?) RETURNING *""",
            (user_id, name, description, currency),
        )
        row = dict(cursor.fetchone())
        self._conn.commit()
        return row

    def get_by_id(self, portfolio_id: int) -> dict[str, Any] | None:
        cursor = self._conn.execute(
            "SELECT * FROM portfolios WHERE id = ?", (portfolio_id,)
        )
        return _row_to_dict(cursor.fetchone())

    def get_by_user_id(self, user_id: int) -> list[dict[str, Any]]:
        cursor = self._conn.execute(
            "SELECT * FROM portfolios WHERE user_id = ?", (user_id,)
        )
        return _rows_to_list(cursor.fetchall())

    def get_with_transactions(self, portfolio_id: int) -> dict[str, Any] | None:
        portfolio = self.get_by_id(portfolio_id)
        if portfolio is None:
            return None
        cursor = self._conn.execute(
            """SELECT t.* FROM transactions t
               WHERE t.portfolio_id = ?
               ORDER BY t.transaction_date ASC""",
            (portfolio_id,),
        )
        portfolio["transactions"] = _rows_to_list(cursor.fetchall())
        return portfolio


class TransactionRepository:
    def __init__(self, db: Database) -> None:
        self._conn = db.connection

    def create(
        self,
        portfolio_id: int,
        ticker: str,
        transaction_type: str,
        quantity: float,
        price: float,
        commission: float = 0.0,
        currency: str = "USD",
        transaction_date: str = "",
        notes: str | None = None,
    ) -> dict[str, Any]:
        total_amount = quantity * price
        cursor = self._conn.execute(
            """INSERT INTO transactions
               (portfolio_id, ticker, transaction_type, quantity, price,
                total_amount, commission, currency, transaction_date, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING *""",
            (
                portfolio_id,
                ticker.upper(),
                transaction_type,
                quantity,
                price,
                total_amount,
                commission,
                currency,
                transaction_date,
                notes,
            ),
        )
        row = dict(cursor.fetchone())
        self._conn.commit()
        return row

    def get_by_portfolio_id(self, portfolio_id: int) -> list[dict[str, Any]]:
        cursor = self._conn.execute(
            "SELECT * FROM transactions WHERE portfolio_id = ? ORDER BY transaction_date ASC",
            (portfolio_id,),
        )
        return _rows_to_list(cursor.fetchall())

    def get_by_ticker(self, ticker: str) -> list[dict[str, Any]]:
        cursor = self._conn.execute(
            "SELECT * FROM transactions WHERE ticker = ? ORDER BY transaction_date ASC",
            (ticker.upper(),),
        )
        return _rows_to_list(cursor.fetchall())


class HistoricalMetricsRepository:
    def __init__(self, db: Database) -> None:
        self._conn = db.connection

    def upsert(
        self,
        ticker: str,
        metric_date: str,
        period_type: str,
        pe_ratio: float | None = None,
        debt_to_equity: float | None = None,
        dcf_value: float | None = None,
        graham_value: float | None = None,
        book_value: float | None = None,
        eps: float | None = None,
        revenue: float | None = None,
        net_income: float | None = None,
    ) -> dict[str, Any]:
        cursor = self._conn.execute(
            """INSERT INTO historical_metrics
               (ticker, metric_date, period_type, pe_ratio, debt_to_equity,
                dcf_value, graham_value, book_value, eps, revenue, net_income)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (ticker, metric_date, period_type) DO UPDATE SET
                 pe_ratio       = excluded.pe_ratio,
                 debt_to_equity = excluded.debt_to_equity,
                 dcf_value      = excluded.dcf_value,
                 graham_value   = excluded.graham_value,
                 book_value     = excluded.book_value,
                 eps            = excluded.eps,
                 revenue        = excluded.revenue,
                 net_income     = excluded.net_income
               RETURNING *""",
            (
                ticker.upper(),
                metric_date,
                period_type,
                pe_ratio,
                debt_to_equity,
                dcf_value,
                graham_value,
                book_value,
                eps,
                revenue,
                net_income,
            ),
        )
        row = dict(cursor.fetchone())
        self._conn.commit()
        return row

    def get_by_ticker(
        self, ticker: str, period_type: str | None = None
    ) -> list[dict[str, Any]]:
        if period_type:
            cursor = self._conn.execute(
                """SELECT * FROM historical_metrics
                   WHERE ticker = ? AND period_type = ?
                   ORDER BY metric_date ASC""",
                (ticker.upper(), period_type),
            )
        else:
            cursor = self._conn.execute(
                """SELECT * FROM historical_metrics
                   WHERE ticker = ? ORDER BY metric_date ASC""",
                (ticker.upper(),),
            )
        return _rows_to_list(cursor.fetchall())

    def upsert_full(self, ticker: str, metric_date: str, data: dict[str, Any]) -> dict[str, Any]:
        cursor = self._conn.execute(
            """INSERT INTO historical_metrics
               (ticker, metric_date, period_type,
                pe_ratio, debt_to_equity, dcf_value, graham_value,
                book_value, eps, revenue, net_income, sector,
                rsi, macd, macd_signal, adx, obv, mfi, vwap,
                stochastic_k, stochastic_d, wyckoff_phase)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT (ticker, metric_date, period_type) DO UPDATE SET
                 pe_ratio=excluded.pe_ratio, debt_to_equity=excluded.debt_to_equity,
                 dcf_value=excluded.dcf_value, graham_value=excluded.graham_value,
                 book_value=excluded.book_value, eps=excluded.eps,
                 revenue=excluded.revenue, net_income=excluded.net_income,
                 sector=excluded.sector,
                 rsi=excluded.rsi, macd=excluded.macd,
                 macd_signal=excluded.macd_signal, adx=excluded.adx,
                 obv=excluded.obv, mfi=excluded.mfi, vwap=excluded.vwap,
                 stochastic_k=excluded.stochastic_k,
                 stochastic_d=excluded.stochastic_d,
                 wyckoff_phase=excluded.wyckoff_phase
               RETURNING *""",
            (
                ticker.upper(), metric_date, data.get("period_type", "daily"),
                data.get("pe_ratio"), data.get("debt_to_equity"),
                data.get("dcf_value"), data.get("graham_value"),
                data.get("book_value"), data.get("eps"),
                data.get("revenue"), data.get("net_income"),
                data.get("sector"),
                data.get("rsi"), data.get("macd"),
                data.get("macd_signal"), data.get("adx"),
                data.get("obv"), data.get("mfi"), data.get("vwap"),
                data.get("stochastic_k"), data.get("stochastic_d"),
                data.get("wyckoff_phase"),
            ),
        )
        row = dict(cursor.fetchone())
        self._conn.commit()
        return row


class ActivePositionsRepository:
    def __init__(self, db: Database) -> None:
        self._conn = db.connection

    def upsert(self, portfolio_id: int, position: dict[str, Any]) -> dict[str, Any]:
        cursor = self._conn.execute(
            """INSERT INTO active_positions_snapshots
               (portfolio_id, ticker, total_shares, avg_cost_basis,
                breakeven_price, current_price, current_value, cost_basis,
                roi_percent, roi_absolute, cagr, real_roi_percent,
                holding_days, inflation_rate)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (portfolio_id, ticker) DO UPDATE SET
                 total_shares     = excluded.total_shares,
                 avg_cost_basis   = excluded.avg_cost_basis,
                 breakeven_price  = excluded.breakeven_price,
                 current_price    = excluded.current_price,
                 current_value    = excluded.current_value,
                 cost_basis       = excluded.cost_basis,
                 roi_percent      = excluded.roi_percent,
                 roi_absolute     = excluded.roi_absolute,
                 cagr             = excluded.cagr,
                 real_roi_percent = excluded.real_roi_percent,
                 holding_days     = excluded.holding_days,
                 inflation_rate   = excluded.inflation_rate,
                 snapshot_date    = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
               RETURNING *""",
            (
                portfolio_id,
                position["ticker"],
                position["total_shares"],
                position["avg_cost_basis"],
                position["breakeven_price"],
                position["current_price"],
                position["current_value"],
                position["cost_basis"],
                position["roi_percent"],
                position["roi_absolute"],
                position.get("cagr"),
                position["real_roi_percent"],
                position["holding_days"],
                position["inflation_rate"],
            ),
        )
        row = dict(cursor.fetchone())
        self._conn.commit()
        return row

    def get_by_portfolio(self, portfolio_id: int) -> list[dict[str, Any]]:
        cursor = self._conn.execute(
            "SELECT * FROM active_positions_snapshots WHERE portfolio_id = ? ORDER BY ticker ASC",
            (portfolio_id,),
        )
        return _rows_to_list(cursor.fetchall())

    def delete_stale(self, portfolio_id: int, active_tickers: list[str]) -> int:
        if not active_tickers:
            cursor = self._conn.execute(
                "DELETE FROM active_positions_snapshots WHERE portfolio_id = ?",
                (portfolio_id,),
            )
        else:
            placeholders = ",".join("?" for _ in active_tickers)
            cursor = self._conn.execute(
                f"DELETE FROM active_positions_snapshots WHERE portfolio_id = ? AND ticker NOT IN ({placeholders})",
                [portfolio_id, *active_tickers],
            )
        self._conn.commit()
        return cursor.rowcount
