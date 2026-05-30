"use client";

import { useState } from "react";
import { ALL_TICKERS, BATCH_SIZE } from "@/lib/tickers";
import { useLiveMarketData } from "@/hooks/use-live-market-data";
import { HeatmapGrid } from "./heatmap-grid";
import { LoadMoreButton } from "./load-more-button";

export function MarketHeatmap() {
  const [visibleCount, setVisibleCount] = useState(BATCH_SIZE);

  const visibleTickers = ALL_TICKERS.slice(0, visibleCount);
  const remaining = ALL_TICKERS.length - visibleCount;
  const { data, isLoading } = useLiveMarketData(visibleTickers, {
    forcePolling: true,
  });

  const handleLoadMore = () => {
    setVisibleCount((prev) => Math.min(prev + BATCH_SIZE, ALL_TICKERS.length));
  };

  return (
    <section className="rounded-lg border border-zinc-800 bg-zinc-950 p-4">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-zinc-100">Market Heatmap</h2>
        <span className="text-xs text-zinc-500">
          {visibleTickers.length} / {ALL_TICKERS.length} tickers
        </span>
      </div>

      {isLoading && visibleTickers.length === 0 ? (
        <p className="text-center text-zinc-500">Loading market data…</p>
      ) : (
        <>
          <HeatmapGrid tickers={visibleTickers} data={data} />
          <LoadMoreButton onClick={handleLoadMore} remaining={remaining} />
        </>
      )}
    </section>
  );
}
