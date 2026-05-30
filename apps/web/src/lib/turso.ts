import { createClient } from "@libsql/client";

export const turso = createClient({
  url: process.env.TURSO_DATABASE_URL || "file:local.db",
  authToken: process.env.TURSO_AUTH_TOKEN,
});

export interface ActivePosition {
  id: number;
  portfolio_id: number;
  ticker: string;
  total_shares: number;
  avg_cost_basis: number;
  breakeven_price: number;
  current_price: number;
  current_value: number;
  cost_basis: number;
  roi_percent: number;
  roi_absolute: number;
  cagr: number | null;
  real_roi_percent: number;
  holding_days: number;
  inflation_rate: number;
  snapshot_date: string;
}

export async function getActivePositions(
  portfolioId: number
): Promise<ActivePosition[]> {
  const result = await turso.execute({
    sql: "SELECT * FROM active_positions_snapshots WHERE portfolio_id = ? ORDER BY ticker ASC",
    args: [portfolioId],
  });

  return result.rows as unknown as ActivePosition[];
}
