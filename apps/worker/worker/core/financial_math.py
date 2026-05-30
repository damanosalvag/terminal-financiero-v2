"""
RED LINE MODULE — Core Financial Mathematics

Every function in this module is a protected calculation under the
RED LINE RULE defined in .ai-skills/03-financial-domain.md.

Rules enforced:
  - No premature rounding at any intermediate step.
  - All intermediate values use 64-bit float precision.
  - Edge cases (zero division, negative periods, empty inputs) raise
    explicit ValueError with descriptive messages.
  - No database, network, or I/O imports — pure math only.
"""

from __future__ import annotations


def calculate_dca(transactions: list[tuple[float, float]]) -> float:
    """Dollar Cost Average / Average Cost Basis.

    Computes the weighted-average purchase price across multiple buy
    transactions.  Each intermediate product ``quantity * price`` is
    accumulated without rounding so the final division preserves full
    64-bit precision.

    Args:
        transactions: Sequence of ``(quantity, price_per_share)`` tuples.
                      Only BUY transactions should be passed.

    Returns:
        Average cost per share (unrounded).

    Raises:
        ValueError: If *transactions* is empty or total shares is zero.
    """
    if not transactions:
        raise ValueError("Cannot calculate DCA: no transactions provided")

    total_cost: float = 0.0
    total_shares: float = 0.0

    for quantity, price_per_share in transactions:
        cost_of_lot: float = quantity * price_per_share
        total_cost += cost_of_lot
        total_shares += quantity

    if total_shares == 0.0:
        raise ValueError("Cannot calculate DCA: total shares is zero")

    average_cost_basis: float = total_cost / total_shares
    return average_cost_basis


def calculate_breakeven(
    total_cost: float,
    total_commissions: float,
    total_shares: float,
) -> float:
    """Break-even price per share.

    The price at which an investor recovers the full cost of acquiring
    the position, including all commissions and fees.

    Args:
        total_cost:        Sum of ``quantity * price`` for all purchases.
        total_commissions: Sum of all commission/fee charges.
        total_shares:      Total number of shares currently held.

    Returns:
        Break-even price (unrounded).

    Raises:
        ValueError: If *total_shares* is zero.
    """
    if total_shares == 0.0:
        raise ValueError("Cannot calculate break-even: total shares is zero")

    cost_plus_fees: float = total_cost + total_commissions
    breakeven_price: float = cost_plus_fees / total_shares
    return breakeven_price


def calculate_roi(
    current_value: float,
    total_cost: float,
) -> tuple[float, float]:
    """Return on Investment — percentage and absolute.

    Args:
        current_value: Market value of the position now
                       (``shares * current_price``).
        total_cost:    Original cost basis of the position.

    Returns:
        ``(roi_percent, roi_absolute)`` where *roi_percent* is expressed
        as a percentage (e.g. 28.57 means 28.57 %) and *roi_absolute*
        is the raw currency gain/loss.

    Raises:
        ValueError: If *total_cost* is zero.
    """
    if total_cost == 0.0:
        raise ValueError("Cannot calculate ROI: total cost is zero")

    roi_absolute: float = current_value - total_cost
    roi_percent: float = (roi_absolute / total_cost) * 100.0
    return roi_percent, roi_absolute


def calculate_cagr(
    beginning_value: float,
    ending_value: float,
    holding_days: int,
) -> float:
    """Compound Annual Growth Rate.

    Uses calendar days (365-day year) to annualise the growth rate.
    The exponent ``1 / years`` is computed in a single expression to
    prevent precision loss from intermediate rounding.

    Formula::

        years = holding_days / 365.0
        CAGR  = (ending_value / beginning_value) ** (1.0 / years) - 1.0

    Args:
        beginning_value: Value at start of period (cost basis).
        ending_value:    Value at end of period (current market value).
        holding_days:    Number of calendar days held.

    Returns:
        CAGR as a decimal (0.10 == 10 %).

    Raises:
        ValueError: If *holding_days* ≤ 0, *beginning_value* ≤ 0,
                    or *ending_value* < 0.
    """
    if holding_days <= 0:
        raise ValueError(
            f"Cannot calculate CAGR: holding period must be positive, got {holding_days}"
        )
    if beginning_value <= 0.0:
        raise ValueError(
            "Cannot calculate CAGR: beginning value must be positive"
        )
    if ending_value < 0.0:
        raise ValueError(
            "Cannot calculate CAGR: ending value cannot be negative"
        )

    years: float = holding_days / 365.0
    growth_ratio: float = ending_value / beginning_value
    exponent: float = 1.0 / years
    cagr: float = growth_ratio ** exponent - 1.0
    return cagr


def calculate_real_return(
    nominal_return: float,
    inflation_rate: float,
) -> float:
    """Inflation-adjusted (real) return — Fisher equation.

    Formula::

        real_return = ((1 + nominal_return) / (1 + inflation_rate)) - 1

    All inputs and outputs are decimals (0.10 == 10 %).

    Args:
        nominal_return:  Nominal return as a decimal.
        inflation_rate:  Annualised CPI inflation as a decimal.

    Returns:
        Real return as a decimal (unrounded).

    Raises:
        ValueError: If ``inflation_rate == -1.0`` (division by zero).
    """
    if inflation_rate == -1.0:
        raise ValueError(
            "Cannot calculate real return: inflation rate of -100% "
            "causes division by zero"
        )

    nominal_factor: float = 1.0 + nominal_return
    inflation_factor: float = 1.0 + inflation_rate
    real_return: float = (nominal_factor / inflation_factor) - 1.0
    return real_return
