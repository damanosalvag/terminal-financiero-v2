import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { PositionsTable } from "./positions-table";
import type { ActivePosition } from "@/lib/turso";

const POSITIVE_POSITION: ActivePosition = {
  id: 1,
  portfolio_id: 1,
  ticker: "AAPL",
  total_shares: 15,
  avg_cost_basis: 153.33,
  breakeven_price: 154.33,
  current_price: 175.0,
  current_value: 2625.0,
  cost_basis: 2300.0,
  roi_percent: 14.13,
  roi_absolute: 325.0,
  cagr: 0.1413,
  real_roi_percent: 8.7,
  holding_days: 366,
  inflation_rate: 0.05,
  snapshot_date: "2025-01-15T00:00:00.000Z",
};

const NEGATIVE_POSITION: ActivePosition = {
  id: 2,
  portfolio_id: 1,
  ticker: "TSLA",
  total_shares: 10,
  avg_cost_basis: 250.0,
  breakeven_price: 251.0,
  current_price: 210.0,
  current_value: 2100.0,
  cost_basis: 2500.0,
  roi_percent: -16.0,
  roi_absolute: -400.0,
  cagr: -0.16,
  real_roi_percent: -20.0,
  holding_days: 300,
  inflation_rate: 0.05,
  snapshot_date: "2025-01-15T00:00:00.000Z",
};

describe("PositionsTable", () => {
  it("renders correct number of rows for two positions", () => {
    render(
      <PositionsTable positions={[POSITIVE_POSITION, NEGATIVE_POSITION]} />
    );
    const rows = screen.getAllByTestId("position-row");
    expect(rows).toHaveLength(2);
  });

  it("applies text-positive class for positive ROI", () => {
    render(
      <PositionsTable positions={[POSITIVE_POSITION, NEGATIVE_POSITION]} />
    );
    const roiCell = screen.getByTestId("roi-AAPL");
    expect(roiCell.className).toContain("text-positive");
    expect(roiCell.className).not.toContain("text-negative");
  });

  it("applies text-negative class for negative ROI", () => {
    render(
      <PositionsTable positions={[POSITIVE_POSITION, NEGATIVE_POSITION]} />
    );
    const roiCell = screen.getByTestId("roi-TSLA");
    expect(roiCell.className).toContain("text-negative");
    expect(roiCell.className).not.toContain("text-positive");
  });

  it("applies conditional classes to Real ROI cells", () => {
    render(
      <PositionsTable positions={[POSITIVE_POSITION, NEGATIVE_POSITION]} />
    );
    expect(screen.getByTestId("real-roi-AAPL").className).toContain(
      "text-positive"
    );
    expect(screen.getByTestId("real-roi-TSLA").className).toContain(
      "text-negative"
    );
  });

  it("applies conditional classes to CAGR cells", () => {
    render(
      <PositionsTable positions={[POSITIVE_POSITION, NEGATIVE_POSITION]} />
    );
    expect(screen.getByTestId("cagr-AAPL").className).toContain(
      "text-positive"
    );
    expect(screen.getByTestId("cagr-TSLA").className).toContain(
      "text-negative"
    );
  });

  it("renders empty state when no positions", () => {
    render(<PositionsTable positions={[]} />);
    expect(screen.getByTestId("empty-state")).toBeInTheDocument();
    expect(screen.queryByTestId("positions-table")).not.toBeInTheDocument();
  });

  it("displays formatted financial values", () => {
    render(<PositionsTable positions={[POSITIVE_POSITION]} />);
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    expect(screen.getByText("$153.33")).toBeInTheDocument();
    expect(screen.getByText("$154.33")).toBeInTheDocument();
    expect(screen.getByText("$175.00")).toBeInTheDocument();

    const roiCell = screen.getByTestId("roi-AAPL");
    expect(roiCell.textContent).toContain("+");
    expect(roiCell.textContent).toContain("14.13");
  });

  it("renders the data table element", () => {
    render(<PositionsTable positions={[POSITIVE_POSITION]} />);
    expect(screen.getByTestId("positions-table")).toBeInTheDocument();
  });
});
