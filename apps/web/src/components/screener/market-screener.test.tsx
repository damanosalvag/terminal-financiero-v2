import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { filterMetrics } from "@/lib/screener-filters";
import { ScreenerTable } from "./screener-table";
import type { ScreenerMetric, ScreenerFilters } from "@/lib/types";

function makeMock(overrides: Partial<ScreenerMetric> = {}): ScreenerMetric {
  return {
    ticker: "TEST",
    metric_date: "2025-01-15",
    sector: "Technology",
    pe_ratio: 25.0,
    dcf_value: 180.0,
    graham_value: null,
    eps: 6.0,
    book_value: 40.0,
    debt_to_equity: 1.5,
    rsi: 55.0,
    macd: 1.2,
    macd_signal: 0.8,
    adx: 28.0,
    obv: 50000000,
    mfi: 60.0,
    vwap: 150.0,
    stochastic_k: 65.0,
    stochastic_d: 62.0,
    wyckoff_phase: "markup",
    ...overrides,
  };
}

const METRICS: ScreenerMetric[] = [
  makeMock({ ticker: "AAPL", sector: "Technology", rsi: 72, pe_ratio: 30 }),
  makeMock({ ticker: "JPM", sector: "Financials", rsi: 45, pe_ratio: 12 }),
  makeMock({ ticker: "XOM", sector: "Energy", rsi: 28, pe_ratio: 8 }),
  makeMock({ ticker: "MSFT", sector: "Technology", rsi: 60, pe_ratio: 35 }),
  makeMock({ ticker: "CAT", sector: "Industrials", rsi: 55, pe_ratio: 18 }),
];

const EMPTY: ScreenerFilters = {
  sector: null,
  rsiMin: null,
  rsiMax: null,
  peMin: null,
  peMax: null,
};

describe("filterMetrics", () => {
  it("returns all when no filters applied", () => {
    const result = filterMetrics(METRICS, EMPTY);
    expect(result).toHaveLength(5);
  });

  it("filters by sector", () => {
    const result = filterMetrics(METRICS, { ...EMPTY, sector: "Technology" });
    expect(result).toHaveLength(2);
    expect(result.every((m) => m.sector === "Technology")).toBe(true);
  });

  it("filters by RSI max (oversold screen)", () => {
    const result = filterMetrics(METRICS, { ...EMPTY, rsiMax: 30 });
    expect(result).toHaveLength(1);
    expect(result[0].ticker).toBe("XOM");
  });

  it("filters by RSI min (overbought screen)", () => {
    const result = filterMetrics(METRICS, { ...EMPTY, rsiMin: 70 });
    expect(result).toHaveLength(1);
    expect(result[0].ticker).toBe("AAPL");
  });

  it("filters by RSI range", () => {
    const result = filterMetrics(METRICS, { ...EMPTY, rsiMin: 40, rsiMax: 65 });
    expect(result).toHaveLength(3);
    const tickers = result.map((m) => m.ticker);
    expect(tickers).toContain("JPM");
    expect(tickers).toContain("MSFT");
    expect(tickers).toContain("CAT");
  });

  it("filters by P/E range", () => {
    const result = filterMetrics(METRICS, { ...EMPTY, peMin: 10, peMax: 20 });
    expect(result).toHaveLength(2);
    const tickers = result.map((m) => m.ticker);
    expect(tickers).toContain("JPM");
    expect(tickers).toContain("CAT");
  });

  it("combines sector and RSI filters", () => {
    const result = filterMetrics(METRICS, {
      ...EMPTY,
      sector: "Technology",
      rsiMax: 65,
    });
    expect(result).toHaveLength(1);
    expect(result[0].ticker).toBe("MSFT");
  });

  it("excludes tickers with null RSI when RSI filter is set", () => {
    const data = [makeMock({ ticker: "NULL_RSI", rsi: null })];
    const result = filterMetrics(data, { ...EMPTY, rsiMin: 0 });
    expect(result).toHaveLength(0);
  });

  it("returns empty array when nothing matches", () => {
    const result = filterMetrics(METRICS, { ...EMPTY, rsiMin: 99 });
    expect(result).toHaveLength(0);
  });
});

describe("ScreenerTable", () => {
  it("renders correct number of rows", () => {
    render(<ScreenerTable metrics={METRICS} />);
    const rows = screen.getAllByTestId("screener-row");
    expect(rows).toHaveLength(5);
  });

  it("shows overbought RSI in text-negative", () => {
    render(<ScreenerTable metrics={[METRICS[0]]} />);
    const cell = screen.getByTestId("rsi-AAPL");
    expect(cell.className).toContain("text-negative");
  });

  it("shows oversold RSI in text-positive", () => {
    render(<ScreenerTable metrics={[METRICS[2]]} />);
    const cell = screen.getByTestId("rsi-XOM");
    expect(cell.className).toContain("text-positive");
  });

  it("shows empty state when no data", () => {
    render(<ScreenerTable metrics={[]} />);
    expect(screen.getByTestId("screener-empty")).toBeInTheDocument();
  });

  it("displays dash for null values", () => {
    const m = makeMock({ ticker: "NULLS", graham_value: null });
    render(<ScreenerTable metrics={[m]} />);
    const cells = screen.getAllByText("—");
    expect(cells.length).toBeGreaterThan(0);
  });
});
