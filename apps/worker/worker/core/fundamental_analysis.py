"""Fundamental Analysis Engine — DCF, Graham, P/E with sector gating.

Sector rules (from .ai-skills/03-financial-domain.md):
  - Technology / Retail  → DCF + P/E only  (Graham → None)
  - Financials           → Graham + P/E only (DCF → None)
  - Industrials / Energy → all three
  - Unknown/other        → all three (conservative default)
"""

from __future__ import annotations

import math
from typing import Any

_TECH_RETAIL = {"technology", "tech", "retail", "consumer cyclical", "consumer defensive", "communication services"}
_FINANCIALS = {"financials", "financial", "financial services", "banks", "insurance"}
_INDUSTRIAL_ENERGY = {"industrials", "energy", "utilities", "basic materials"}


def _normalise_sector(sector: str | None) -> str:
    if sector is None:
        return ""
    return sector.strip().lower()


def calculate_dcf(
    free_cash_flow: float,
    growth_rate: float,
    discount_rate: float,
    sector: str | None = None,
) -> float | None:
    s = _normalise_sector(sector)
    if s in _FINANCIALS:
        return None

    if discount_rate <= growth_rate:
        return None
    if free_cash_flow <= 0.0:
        return None

    terminal_value: float = free_cash_flow * (1.0 + growth_rate) / (discount_rate - growth_rate)
    return terminal_value


def calculate_graham(
    eps: float,
    book_value: float,
    sector: str | None = None,
) -> float | None:
    s = _normalise_sector(sector)
    if s in _TECH_RETAIL:
        return None

    if eps <= 0.0 or book_value <= 0.0:
        return None

    product: float = 22.5 * eps * book_value
    graham_number: float = math.sqrt(product)
    return graham_number


def calculate_pe(
    price: float,
    eps: float,
    sector: str | None = None,  # noqa: ARG001
) -> float | None:
    if eps == 0.0:
        return None
    pe_ratio: float = price / eps
    return pe_ratio


def run_fundamental_analysis(
    sector: str | None,
    price: float | None = None,
    eps: float | None = None,
    book_value: float | None = None,
    free_cash_flow: float | None = None,
    growth_rate: float = 0.05,
    discount_rate: float = 0.10,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "dcf_value": None,
        "graham_value": None,
        "pe_ratio": None,
        "sector": sector,
    }

    if free_cash_flow is not None:
        result["dcf_value"] = calculate_dcf(
            free_cash_flow, growth_rate, discount_rate, sector
        )

    if eps is not None and book_value is not None:
        result["graham_value"] = calculate_graham(eps, book_value, sector)

    if price is not None and eps is not None:
        result["pe_ratio"] = calculate_pe(price, eps, sector)

    return result
