"""Technical Analysis Engine — vectorised Pandas/NumPy indicators.

Every function accepts a DataFrame with columns
``Open, High, Low, Close, Volume`` and returns the **latest scalar
value** (or ``None`` when the dataset is too short).  All intermediate
computations use in-place Series operations to avoid unnecessary copies.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

MIN_ROWS_FULL = 250


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> float | None:
    if len(df) < period + 1:
        return None
    delta: pd.Series = df["Close"].diff()
    gain: pd.Series = delta.clip(lower=0.0)
    loss: pd.Series = (-delta).clip(lower=0.0)
    avg_gain: pd.Series = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss: pd.Series = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    rs: pd.Series = avg_gain / avg_loss
    rsi: pd.Series = 100.0 - (100.0 / (1.0 + rs))
    val = rsi.iloc[-1]
    return None if pd.isna(val) else float(val)


def calculate_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[float | None, float | None]:
    if len(df) < slow + signal:
        return None, None
    ema_fast: pd.Series = df["Close"].ewm(span=fast, adjust=False).mean()
    ema_slow: pd.Series = df["Close"].ewm(span=slow, adjust=False).mean()
    macd_line: pd.Series = ema_fast - ema_slow
    signal_line: pd.Series = macd_line.ewm(span=signal, adjust=False).mean()
    m = macd_line.iloc[-1]
    s = signal_line.iloc[-1]
    return (
        None if pd.isna(m) else float(m),
        None if pd.isna(s) else float(s),
    )


def calculate_adx(df: pd.DataFrame, period: int = 14) -> float | None:
    if len(df) < period * 2:
        return None
    high = df["High"]
    low = df["Low"]
    close = df["Close"]

    plus_dm = high.diff().clip(lower=0.0)
    minus_dm = (-low.diff()).clip(lower=0.0)
    plus_dm[plus_dm < minus_dm] = 0.0
    minus_dm[minus_dm < plus_dm] = 0.0

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    atr = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    plus_di = 100.0 * plus_dm.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean() / atr

    di_sum = plus_di + minus_di
    di_sum = di_sum.replace(0.0, np.nan)
    dx = (plus_di - minus_di).abs() / di_sum * 100.0
    adx = dx.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    val = adx.iloc[-1]
    return None if pd.isna(val) else float(val)


def calculate_obv(df: pd.DataFrame) -> float | None:
    if len(df) < 2:
        return None
    direction = np.sign(df["Close"].diff())
    obv = (direction * df["Volume"]).fillna(0.0).cumsum()
    val = obv.iloc[-1]
    return None if pd.isna(val) else float(val)


def calculate_mfi(df: pd.DataFrame, period: int = 14) -> float | None:
    if len(df) < period + 1:
        return None
    tp: pd.Series = (df["High"] + df["Low"] + df["Close"]) / 3.0
    mf: pd.Series = tp * df["Volume"]
    delta_tp: pd.Series = tp.diff()

    pos_mf = mf.where(delta_tp > 0, 0.0)
    neg_mf = mf.where(delta_tp < 0, 0.0)

    pos_sum: pd.Series = pos_mf.rolling(window=period, min_periods=period).sum()
    neg_sum: pd.Series = neg_mf.rolling(window=period, min_periods=period).sum()

    neg_sum = neg_sum.replace(0.0, np.nan)
    mf_ratio = pos_sum / neg_sum
    mfi_val: pd.Series = 100.0 - (100.0 / (1.0 + mf_ratio))
    val = mfi_val.iloc[-1]
    return None if pd.isna(val) else float(val)


def calculate_vwap(df: pd.DataFrame) -> float | None:
    if len(df) < 1:
        return None
    tp: pd.Series = (df["High"] + df["Low"] + df["Close"]) / 3.0
    cum_tp_vol: pd.Series = (tp * df["Volume"]).cumsum()
    cum_vol: pd.Series = df["Volume"].cumsum()
    cum_vol = cum_vol.replace(0.0, np.nan)
    vwap: pd.Series = cum_tp_vol / cum_vol
    val = vwap.iloc[-1]
    return None if pd.isna(val) else float(val)


def calculate_stochastic(
    df: pd.DataFrame, k_period: int = 14, d_period: int = 3
) -> tuple[float | None, float | None]:
    if len(df) < k_period + d_period:
        return None, None
    low_min: pd.Series = df["Low"].rolling(window=k_period, min_periods=k_period).min()
    high_max: pd.Series = df["High"].rolling(window=k_period, min_periods=k_period).max()
    denom = high_max - low_min
    denom = denom.replace(0.0, np.nan)
    k: pd.Series = (df["Close"] - low_min) / denom * 100.0
    d: pd.Series = k.rolling(window=d_period, min_periods=d_period).mean()
    kv = k.iloc[-1]
    dv = d.iloc[-1]
    return (
        None if pd.isna(kv) else float(kv),
        None if pd.isna(dv) else float(dv),
    )


def detect_wyckoff_phase(df: pd.DataFrame, lookback: int = 50) -> str | None:
    if len(df) < lookback:
        return None
    recent = df.tail(lookback)
    close = recent["Close"]
    volume = recent["Volume"]

    sma = close.rolling(window=20, min_periods=20).mean()
    if sma.isna().all():
        return None

    slope = (sma.iloc[-1] - sma.iloc[-10]) / sma.iloc[-10] if sma.iloc[-10] != 0 else 0.0

    price_range = (close.max() - close.min()) / close.mean() if close.mean() != 0 else 0.0

    first_half_vol = float(volume.iloc[: lookback // 2].mean())
    second_half_vol = float(volume.iloc[lookback // 2 :].mean())
    vol_trend = (second_half_vol - first_half_vol) / first_half_vol if first_half_vol != 0 else 0.0

    if price_range < 0.10 and slope > -0.02 and vol_trend > 0.05:
        return "accumulation"
    if price_range < 0.10 and slope < 0.02 and vol_trend > 0.05:
        return "distribution"
    if slope > 0.02:
        return "markup"
    if slope < -0.02:
        return "markdown"
    return "ranging"


def run_all_technicals(df: pd.DataFrame) -> dict[str, Any]:
    rsi = calculate_rsi(df)
    macd_val, macd_sig = calculate_macd(df)
    adx = calculate_adx(df)
    obv = calculate_obv(df)
    mfi = calculate_mfi(df)
    vwap = calculate_vwap(df)
    stoch_k, stoch_d = calculate_stochastic(df)
    wyckoff = detect_wyckoff_phase(df)

    return {
        "rsi": rsi,
        "macd": macd_val,
        "macd_signal": macd_sig,
        "adx": adx,
        "obv": obv,
        "mfi": mfi,
        "vwap": vwap,
        "stochastic_k": stoch_k,
        "stochastic_d": stoch_d,
        "wyckoff_phase": wyckoff,
    }
