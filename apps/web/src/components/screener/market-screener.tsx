"use client";

import { useState, useEffect, useMemo } from "react";
import type { ScreenerMetric, ScreenerFilters } from "@/lib/types";
import { filterMetrics } from "@/lib/screener-filters";
import { ScreenerTable } from "./screener-table";

const DEFAULT_FILTERS: ScreenerFilters = {
  sector: null,
  rsiMin: null,
  rsiMax: null,
  peMin: null,
  peMax: null,
};

export function MarketScreener() {
  const [metrics, setMetrics] = useState<ScreenerMetric[]>([]);
  const [filters, setFilters] = useState<ScreenerFilters>(DEFAULT_FILTERS);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("/api/screener")
      .then((r) => r.json())
      .then((data: ScreenerMetric[]) => {
        setMetrics(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const filtered = useMemo(
    () => filterMetrics(metrics, filters),
    [metrics, filters]
  );

  const sectors = useMemo(() => {
    const set = new Set(metrics.map((m) => m.sector).filter(Boolean) as string[]);
    return Array.from(set).sort();
  }, [metrics]);

  const updateFilter = <K extends keyof ScreenerFilters>(
    key: K,
    value: ScreenerFilters[K]
  ) => setFilters((prev) => ({ ...prev, [key]: value }));

  return (
    <section className="rounded-lg border border-border-primary bg-bg-surface p-6">
      <h2 className="mb-4 text-lg font-semibold text-text-primary">
        Market Screener
      </h2>

      <div className="mb-4 flex flex-wrap items-end gap-4">
        <label className="flex flex-col gap-1 text-xs text-text-secondary">
          Sector
          <select
            data-testid="filter-sector"
            className="rounded border border-border-primary bg-bg-elevated px-2 py-1 text-sm text-text-primary"
            value={filters.sector ?? ""}
            onChange={(e) =>
              updateFilter("sector", e.target.value || null)
            }
          >
            <option value="">All</option>
            {sectors.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-1 text-xs text-text-secondary">
          RSI Min
          <input
            data-testid="filter-rsi-min"
            type="number"
            className="w-20 rounded border border-border-primary bg-bg-elevated px-2 py-1 text-sm text-text-primary"
            placeholder="0"
            onChange={(e) =>
              updateFilter("rsiMin", e.target.value ? Number(e.target.value) : null)
            }
          />
        </label>

        <label className="flex flex-col gap-1 text-xs text-text-secondary">
          RSI Max
          <input
            data-testid="filter-rsi-max"
            type="number"
            className="w-20 rounded border border-border-primary bg-bg-elevated px-2 py-1 text-sm text-text-primary"
            placeholder="100"
            onChange={(e) =>
              updateFilter("rsiMax", e.target.value ? Number(e.target.value) : null)
            }
          />
        </label>

        <label className="flex flex-col gap-1 text-xs text-text-secondary">
          P/E Min
          <input
            data-testid="filter-pe-min"
            type="number"
            className="w-20 rounded border border-border-primary bg-bg-elevated px-2 py-1 text-sm text-text-primary"
            onChange={(e) =>
              updateFilter("peMin", e.target.value ? Number(e.target.value) : null)
            }
          />
        </label>

        <label className="flex flex-col gap-1 text-xs text-text-secondary">
          P/E Max
          <input
            data-testid="filter-pe-max"
            type="number"
            className="w-20 rounded border border-border-primary bg-bg-elevated px-2 py-1 text-sm text-text-primary"
            onChange={(e) =>
              updateFilter("peMax", e.target.value ? Number(e.target.value) : null)
            }
          />
        </label>
      </div>

      {loading ? (
        <p className="text-center text-text-muted">Loading screener data…</p>
      ) : (
        <ScreenerTable metrics={filtered} />
      )}
    </section>
  );
}
