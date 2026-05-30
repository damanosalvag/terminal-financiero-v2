"use client";

import type { MarketPriceMap } from "@/lib/types";
import { HeatmapCell } from "./heatmap-cell";

interface HeatmapGridProps {
  tickers: string[];
  data: MarketPriceMap | undefined;
}

export function HeatmapGrid({ tickers, data }: HeatmapGridProps) {
  return (
    <div className="grid grid-cols-5 gap-1 sm:grid-cols-8 md:grid-cols-10 lg:grid-cols-12">
      {tickers.map((ticker) => (
        <HeatmapCell key={ticker} ticker={ticker} data={data?.[ticker]} />
      ))}
    </div>
  );
}
