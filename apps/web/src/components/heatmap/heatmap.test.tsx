import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import type { MarketPriceMap } from "@/lib/types";
import { ALL_TICKERS, BATCH_SIZE } from "@/lib/tickers";

vi.mock("@/hooks/use-live-market-data", () => ({
  useLiveMarketData: vi.fn(),
}));

import { useLiveMarketData } from "@/hooks/use-live-market-data";
import { MarketHeatmap } from "./market-heatmap";
import { HeatmapGrid } from "./heatmap-grid";

function generateMockData(tickers: string[]): MarketPriceMap {
  const data: MarketPriceMap = {};
  tickers.forEach((ticker, i) => {
    const base = 100 + i * 2.5;
    const change = (i % 5) - 2;
    data[ticker] = {
      price: base + change,
      open: base,
      high: base + Math.abs(change) + 1,
      low: base - Math.abs(change) - 1,
      volume: 1_000_000 * (i + 1),
      change,
      change_percent: (change / base) * 100,
    };
  });
  return data;
}

describe("MarketHeatmap", () => {
  beforeEach(() => {
    vi.mocked(useLiveMarketData).mockReturnValue({
      data: generateMockData(ALL_TICKERS),
      error: undefined,
      isLoading: false,
    });
  });

  it(`renders exactly ${BATCH_SIZE} blocks initially`, () => {
    render(<MarketHeatmap />);
    const cells = screen.getAllByTestId("heatmap-cell");
    expect(cells).toHaveLength(BATCH_SIZE);
  });

  it("shows Load More button with correct remaining count", () => {
    render(<MarketHeatmap />);
    const button = screen.getByTestId("load-more-button");
    expect(button).toBeInTheDocument();
    expect(button.textContent).toContain(
      `${ALL_TICKERS.length - BATCH_SIZE} remaining`
    );
  });

  it("increases rendered blocks to 100 after clicking Load More", () => {
    render(<MarketHeatmap />);

    const cellsBefore = screen.getAllByTestId("heatmap-cell");
    expect(cellsBefore).toHaveLength(BATCH_SIZE);

    const button = screen.getByTestId("load-more-button");
    fireEvent.click(button);

    const cellsAfter = screen.getAllByTestId("heatmap-cell");
    expect(cellsAfter).toHaveLength(BATCH_SIZE * 2);
  });

  it("hides Load More button when all tickers are loaded", () => {
    render(<MarketHeatmap />);
    const totalClicks = Math.ceil(ALL_TICKERS.length / BATCH_SIZE);

    for (let i = 0; i < totalClicks; i++) {
      const btn = screen.queryByTestId("load-more-button");
      if (btn) fireEvent.click(btn);
    }

    expect(screen.queryByTestId("load-more-button")).not.toBeInTheDocument();
    const cells = screen.getAllByTestId("heatmap-cell");
    expect(cells).toHaveLength(ALL_TICKERS.length);
  });

  it("displays ticker symbols in cells", () => {
    render(<MarketHeatmap />);
    const firstTicker = ALL_TICKERS[0];
    expect(screen.getByText(firstTicker)).toBeInTheDocument();
  });
});

describe("HeatmapGrid", () => {
  it("renders fewer blocks when dataset is smaller than batch size", () => {
    const smallList = ["AAPL", "MSFT", "TSLA"];
    const mockData = generateMockData(smallList);

    render(<HeatmapGrid tickers={smallList} data={mockData} />);
    const cells = screen.getAllByTestId("heatmap-cell");
    expect(cells).toHaveLength(3);
    expect(cells.length).toBeLessThan(BATCH_SIZE);
  });

  it("renders cells without data gracefully", () => {
    const tickers = ["AAPL", "GHOST"];
    const mockData = generateMockData(["AAPL"]);

    render(<HeatmapGrid tickers={tickers} data={mockData} />);
    const cells = screen.getAllByTestId("heatmap-cell");
    expect(cells).toHaveLength(2);
    expect(screen.getByText("--")).toBeInTheDocument();
  });
});
