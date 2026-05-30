# Financial Domain Rules

These rules are mandatory. Read and follow them before executing any task.

---

## RED LINE RULE — Active Position Formulas

**This is a critical, non-negotiable rule.**

All formulas for active positions MUST be strictly preserved from the legacy logic. The following calculations are protected:

- **Return on Investment (ROI)**
- **Compound Interest**
- **Inflation-adjusted Returns**
- **Dollar Cost Averaging (DCA)**
- **Break-even Points**

No variable or calculation step in these formulas can be omitted, renamed in a way that changes semantics, or simplified in a way that alters the result. When implementing or refactoring these calculations:

1. Preserve every intermediate variable.
2. Preserve the exact order of operations.
3. Preserve all edge-case handling from the original logic.
4. Any change to these formulas requires explicit user approval.

## Mathematical Precision

- Use **decimals and floats appropriately** throughout all financial calculations.
- **NEVER round prematurely** during intermediate calculation steps. Rounding is only permitted on the final display value.
- Use sufficient decimal precision (at minimum 64-bit floating point) for all intermediate results.
- When dealing with currency, maintain at least 4 decimal places during computation; round to 2 decimal places only for final display.

---

## STRICT GOTCHAS — yfinance Library

**These rules are non-negotiable. Violating any of them causes silent data corruption.**

1. **`dividendYield` and `debtToEquity` are already percentages.** yfinance returns these as direct percentage values (e.g., `5.5` means 5.5%). DO NOT multiply by 100. Doing so produces values like 550% which are catastrophically wrong for financial models.

2. **`yf.download()` with multiple tickers returns MultiIndex columns.** The DataFrame columns are a `pd.MultiIndex` with levels `(Price, Ticker)` — e.g., `("Close", "AAPL")`. The code MUST detect and handle this structure explicitly using `isinstance(df.columns, pd.MultiIndex)`. Never assume flat columns when downloading more than one ticker.

3. **NEVER use `requests.Session()` with `yf.Ticker(session=...)`.** This breaks yfinance's internal crumb/cookie handshake and causes silent failures where no error is raised but data is empty or stale. Let yfinance manage its own HTTP sessions.

4. **Date differences must use `(date1 - date2).days` on proper date/datetime objects.** Always ensure both operands are of type `datetime.date` or `datetime.datetime` before computing `.days`. Never call `.days` on a raw integer or assume the subtraction result type without checking.

---

## STRICT SECTOR VALUATION RULES

**These rules determine which valuation models are valid per sector. Applying the wrong model to a sector produces misleading intrinsic values.**

1. **Technology / Retail sectors:** Use **DCF + P/E ONLY**. DO NOT use Graham formulas — Graham Number relies on book-value stability that tech and retail companies structurally lack.

2. **Financials sector (banks, insurance, asset management):** Use **Graham + P/E ONLY**. DO NOT use DCF — bank cash flows are distorted by loan-loss provisions and regulatory capital requirements, making DCF unreliable.

3. **Industrials / Energy sectors:** Use **all three models (DCF, Graham, P/E)**. These sectors have stable enough cash flows for DCF, tangible book values for Graham, and earnings visibility for P/E.

4. **Implementation rule:** When the sector does not permit a model, the function MUST return `None` (Python) or `null` (TypeScript) for that metric. Never return zero — zero implies the intrinsic value was calculated and is worthless, which is semantically wrong.
