"use client";

import type { ActivePosition } from "@/lib/turso";

interface PositionsTableProps {
  positions: ActivePosition[];
}

function fmt(value: number, decimals = 2): string {
  return value.toFixed(decimals);
}

function pctClass(value: number): string {
  if (value > 0) return "text-positive";
  if (value < 0) return "text-negative";
  return "text-text-muted";
}

export function PositionsTable({ positions }: PositionsTableProps) {
  if (positions.length === 0) {
    return (
      <p data-testid="empty-state" className="py-8 text-center text-text-secondary">
        No active positions
      </p>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table data-testid="positions-table" className="w-full text-sm">
        <thead>
          <tr className="border-b border-border-primary text-left text-xs uppercase tracking-wider text-text-muted">
            <th className="px-3 py-3">Ticker</th>
            <th className="px-3 py-3 text-right">Qty</th>
            <th className="px-3 py-3 text-right">DCA</th>
            <th className="px-3 py-3 text-right">Break-even</th>
            <th className="px-3 py-3 text-right">Price</th>
            <th className="px-3 py-3 text-right">ROI %</th>
            <th className="px-3 py-3 text-right">Real ROI %</th>
            <th className="px-3 py-3 text-right">CAGR %</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((p) => (
            <tr
              key={p.ticker}
              data-testid="position-row"
              className="border-b border-border-subtle transition-colors hover:bg-bg-elevated"
            >
              <td className="px-3 py-3 font-mono font-bold text-accent">{p.ticker}</td>
              <td className="px-3 py-3 text-right font-mono text-text-primary">
                {fmt(p.total_shares)}
              </td>
              <td className="px-3 py-3 text-right font-mono text-text-primary">
                ${fmt(p.avg_cost_basis)}
              </td>
              <td className="px-3 py-3 text-right font-mono text-text-primary">
                ${fmt(p.breakeven_price)}
              </td>
              <td className="px-3 py-3 text-right font-mono text-text-primary">
                ${fmt(p.current_price)}
              </td>
              <td
                data-testid={`roi-${p.ticker}`}
                className={`px-3 py-3 text-right font-mono font-semibold ${pctClass(p.roi_percent)}`}
              >
                {p.roi_percent > 0 ? "+" : ""}
                {fmt(p.roi_percent)}%
              </td>
              <td
                data-testid={`real-roi-${p.ticker}`}
                className={`px-3 py-3 text-right font-mono ${pctClass(p.real_roi_percent)}`}
              >
                {p.real_roi_percent > 0 ? "+" : ""}
                {fmt(p.real_roi_percent)}%
              </td>
              <td
                data-testid={`cagr-${p.ticker}`}
                className={`px-3 py-3 text-right font-mono ${p.cagr !== null ? pctClass(p.cagr * 100) : "text-text-muted"}`}
              >
                {p.cagr !== null
                  ? `${p.cagr * 100 > 0 ? "+" : ""}${fmt(p.cagr * 100)}%`
                  : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
