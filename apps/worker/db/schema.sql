PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    email       TEXT    NOT NULL UNIQUE,
    name        TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS portfolios (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    name        TEXT    NOT NULL,
    description TEXT,
    currency    TEXT    NOT NULL DEFAULT 'USD',
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_portfolios_user_id ON portfolios (user_id);

CREATE TABLE IF NOT EXISTS transactions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_id        INTEGER NOT NULL,
    ticker              TEXT    NOT NULL,
    transaction_type    TEXT    NOT NULL CHECK (transaction_type IN ('BUY', 'SELL')),
    quantity            REAL    NOT NULL CHECK (quantity > 0),
    price               REAL    NOT NULL CHECK (price >= 0),
    total_amount        REAL    NOT NULL CHECK (total_amount >= 0),
    commission          REAL    NOT NULL DEFAULT 0.0 CHECK (commission >= 0),
    currency            TEXT    NOT NULL DEFAULT 'USD',
    transaction_date    TEXT    NOT NULL,
    notes               TEXT,
    created_at          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    FOREIGN KEY (portfolio_id) REFERENCES portfolios (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_transactions_portfolio_id ON transactions (portfolio_id);
CREATE INDEX IF NOT EXISTS idx_transactions_ticker ON transactions (ticker);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions (transaction_date);

CREATE TABLE IF NOT EXISTS historical_metrics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker          TEXT    NOT NULL,
    metric_date     TEXT    NOT NULL,
    period_type     TEXT    NOT NULL CHECK (period_type IN ('daily', 'quarterly')),
    pe_ratio        REAL,
    debt_to_equity  REAL,
    dcf_value       REAL,
    graham_value    REAL,
    book_value      REAL,
    eps             REAL,
    revenue         REAL,
    net_income      REAL,
    sector          TEXT,
    rsi             REAL,
    macd            REAL,
    macd_signal     REAL,
    adx             REAL,
    obv             REAL,
    mfi             REAL,
    vwap            REAL,
    stochastic_k    REAL,
    stochastic_d    REAL,
    wyckoff_phase   TEXT,
    created_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    UNIQUE (ticker, metric_date, period_type)
);

CREATE INDEX IF NOT EXISTS idx_historical_metrics_ticker ON historical_metrics (ticker);
CREATE INDEX IF NOT EXISTS idx_historical_metrics_date ON historical_metrics (metric_date);

CREATE TABLE IF NOT EXISTS active_positions_snapshots (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_id        INTEGER NOT NULL,
    ticker              TEXT    NOT NULL,
    total_shares        REAL    NOT NULL,
    avg_cost_basis      REAL    NOT NULL,
    breakeven_price     REAL    NOT NULL,
    current_price       REAL    NOT NULL,
    current_value       REAL    NOT NULL,
    cost_basis          REAL    NOT NULL,
    roi_percent         REAL    NOT NULL,
    roi_absolute        REAL    NOT NULL,
    cagr                REAL,
    real_roi_percent    REAL    NOT NULL,
    holding_days        INTEGER NOT NULL,
    inflation_rate      REAL    NOT NULL DEFAULT 0.0,
    snapshot_date       TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    FOREIGN KEY (portfolio_id) REFERENCES portfolios (id) ON DELETE CASCADE,
    UNIQUE (portfolio_id, ticker)
);

CREATE INDEX IF NOT EXISTS idx_snapshots_portfolio ON active_positions_snapshots (portfolio_id);
CREATE INDEX IF NOT EXISTS idx_snapshots_ticker ON active_positions_snapshots (ticker);
