# Architecture & Backend Rules

These rules are mandatory. Read and follow them before executing any task.

---

## Database Strategy

- **Turso (libSQL):** Used STRICTLY for low-frequency and historical relational data (e.g., user portfolios, transaction history, static reference data). Never use Turso for real-time or high-frequency data.
- **Redis (Upstash):** Used STRICTLY for high-frequency live market data (e.g., streaming quotes, intraday price ticks, real-time aggregations). Never use Redis for relational or historical data that belongs in Turso.

## Python Worker

- The Python worker (`apps/worker`) acts PURELY as an asynchronous background worker.
- Its responsibilities are limited to:
  - Heavy financial math computations using **Pandas** and **NumPy**.
  - Bulk data downloads via **yfinance**.
  - Writing processed results to Turso or Redis as appropriate.
- The Python worker **NEVER** serves UI requests directly. It has no HTTP endpoints for the frontend. All communication flows through the database layer (Turso/Redis).

## Testing

- **Every module** requires unit tests verifying functionality BEFORE moving to the next step.
- Python modules must have corresponding **Pytest** test files in `apps/worker/tests/`.
- TypeScript modules must have corresponding **Vitest** test files co-located in `apps/web/src/`.
- No feature or module is considered complete until its tests pass.
- Test files must cover both happy paths and edge cases.

---

## AI Integration Rules (DeepSeek)

### AI Determinism
- All external AI calls (DeepSeek) MUST include explicit system instructions to return **ONLY a valid JSON object** — no markdown fences, no preamble, no trailing text.
- The backend MUST validate the returned structure using a `try/except` block with `json.loads()` and explicit field-type checks before processing. Never trust raw AI output.

### Defensive Resiliency
- AI API calls MUST implement **strict timeouts** (default 30 s).
- Retry logic MUST use **exponential backoff** (`delay = base * 2^attempt`).  Maximum 3 retries.
- On final failure the caller receives `None` — never an unhandled exception.

---

## Production Security Gotchas

1. **CORS:** `allow_origins=["*"]` is STRICTLY incompatible with `allow_credentials=True`. Using both simultaneously silently disables credential forwarding in every modern browser.

2. **Cookies:** `SameSite=None` MUST require `Secure=True` in production. Without it the cookie is rejected by Chrome/Firefox/Safari and auth will silently break.

3. **Timing attacks:** Password and auth-token comparisons MUST use `hmac.compare_digest()` to prevent timing-based side channels. Never use `==` for secret comparison.

4. **Error surfaces:** ALL error responses must be handled gracefully. Never expose backend stack traces, internal paths, or dependency versions to the client. If an AI call or DB query fails, return a structured error JSON — never crash the UI.
