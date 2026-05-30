"use client";

import type { ScreenerMetric } from "@/lib/types";

interface ScreenerTableProps {
  metrics: ScreenerMetric[];
}

function fmt(v: number | null, d = 2): string {
  if (v === null) return "—";
  return v.toFixed(d);
}

function rsiClass(v: number | null): string {
  if (v === null) return "text-text-muted";
  if (v >= 70) return "text-negative";
  if (v <= 30) return "text-positive";
  return "text-text-primary";
}

export function ScreenerTable({ metrics }: ScreenerTableProps) {
  if (metrics.length === 0) {
    return (
      <p data-testid="screener-empty" className="py-8 text-center text-text-secondary">
        No tickers match the current filters
      </p>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table data-testid="screener-table" className="w-full text-sm">
        <thead>
          <tr className="border-b border-border-primary text-left text-xs uppercase tracking-wider text-text-muted">
            <th className="px-3 py-2">Ticker</th>
            <th className="px-3 py-2">Sector</th>
            <th className="px-3 py-2 text-right">RSI</th>
            <th className="px-3 py-2 text-right">MACD</th>
            <th className="px-3 py-2 text-right">ADX</th>
            <th className="px-3 py-2 text-right">MFI</th>
            <th className="px-3 py-2 text-right">P/E</th>
            <th className="px-3 py-2 text-right">DCF</th>
            <th className="px-3 py-2 text-right">Graham</th>
            <th className="px-3 py-2">Wyckoff</th>
          </tr>
        </thead>
        <tbody>
          {metrics.map((m) => (
            <tr
              key={m.ticker}
              data-testid="screener-row"
              className="border-b border-border-subtle transition-colors hover:bg-bg-elevated"
            >
              <td className="px-3 py-2 font-mono font-bold text-accent">{m.ticker}</td>
              <td className="px-3 py-2 text-text-secondary">{m.sector ?? "—"}</td>
              <td data-testid={`rsi-${m.ticker}`} className={`px-3 py-2 text-right font-mono ${rsiClass(m.rsi)}`}>
                {fmt(m.rsi)}
              </td>
              <td className="px-3 py-2 text-right font-mono text-text-primary">{fmt(m.macd)}</td>
              <td className="px-3 py-2 text-right font-mono text-text-primary">{fmt(m.adx)}</td>
              <td className="px-3 py-2 text-right font-mono text-text-primary">{fmt(m.mfi)}</td>
              <td className="px-3 py-2 text-right font-mono text-text-primary">{fmt(m.pe_ratio)}</td>
              <td className="px-3 py-2 text-right font-mono text-text-primary">{fmt(m.dcf_value)}</td>
              <td className="px-3 py-2 text-right font-mono text-text-primary">{fmt(m.graham_value)}</td>
              <td className="px-3 py-2 font-mono text-text-secondary">{m.wyckoff_phase ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
