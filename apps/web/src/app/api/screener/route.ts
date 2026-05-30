import { NextResponse } from "next/server";
import { turso } from "@/lib/turso";
import type { ScreenerMetric } from "@/lib/types";

export async function GET() {
  const result = await turso.execute(
    `SELECT ticker, metric_date, sector, pe_ratio, dcf_value,
            graham_value, eps, book_value, debt_to_equity,
            rsi, macd, macd_signal, adx, obv, mfi, vwap,
            stochastic_k, stochastic_d, wyckoff_phase
     FROM historical_metrics
     WHERE period_type = 'daily'
     ORDER BY ticker ASC`
  );

  const metrics: ScreenerMetric[] = result.rows as unknown as ScreenerMetric[];
  return NextResponse.json(metrics);
}
