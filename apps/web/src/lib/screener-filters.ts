import type { ScreenerMetric, ScreenerFilters } from "@/lib/types";

export function filterMetrics(
  metrics: ScreenerMetric[],
  filters: ScreenerFilters
): ScreenerMetric[] {
  return metrics.filter((m) => {
    if (filters.sector && m.sector?.toLowerCase() !== filters.sector.toLowerCase())
      return false;

    if (filters.rsiMin !== null && (m.rsi === null || m.rsi < filters.rsiMin))
      return false;
    if (filters.rsiMax !== null && (m.rsi === null || m.rsi > filters.rsiMax))
      return false;

    if (filters.peMin !== null && (m.pe_ratio === null || m.pe_ratio < filters.peMin))
      return false;
    if (filters.peMax !== null && (m.pe_ratio === null || m.pe_ratio > filters.peMax))
      return false;

    return true;
  });
}
