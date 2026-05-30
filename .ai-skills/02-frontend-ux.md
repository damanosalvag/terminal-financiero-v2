# Frontend & UX Rules

These rules are mandatory. Read and follow them before executing any task.

---

## Tech Stack

- **Next.js App Router** is the framework. All routing uses the `app/` directory convention.
- **React Server Components (RSC)** must be used for all Turso (libSQL) database reads. Server components fetch historical/relational data on the server side.
- **SWR or React Query** must be used for Redis (Upstash) live data polling on the client side. Client components handle real-time market data with appropriate polling intervals.

## Heatmap Requirements

- The heatmap MUST include symbols from all of the following indices:
  - **NASDAQ**
  - **S&P 500**
  - **Russell 1000**
  - **DJIA (Dow Jones Industrial Average)**
- Missing any index is a violation of requirements.

## Heatmap Pagination

- **Strict limitation:** Render a MAXIMUM of 50 tickers initially on first load.
- Implement a **"Load More"** button that fetches the next 50 tickers sequentially.
- This pagination prevents DOM overload and ensures smooth rendering performance.
- Never render all tickers at once regardless of total count.

## UI/UX Standards

- **Institutional dark theme** is mandatory. All components must adhere to a dark color palette suitable for professional financial terminals.
- Components must be **highly modular** — small, reusable, single-responsibility.
- **Strict separation of concerns:**
  - UI components handle rendering and user interaction only.
  - Data fetching logic lives in dedicated hooks, utilities, or server components — never inline in UI components.
