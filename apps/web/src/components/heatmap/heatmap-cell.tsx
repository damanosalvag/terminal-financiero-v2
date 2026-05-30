"use client";

import type { TickerData } from "@/lib/types";

interface HeatmapCellProps {
  ticker: string;
  data: TickerData | undefined;
}

function getColorClass(changePercent: number | undefined): string {
  if (changePercent === undefined) return "bg-zinc-800";
  if (changePercent >= 3) return "bg-green-700";
  if (changePercent >= 1) return "bg-green-600/80";
  if (changePercent > 0) return "bg-green-900/60";
  if (changePercent <= -3) return "bg-red-700";
  if (changePercent <= -1) return "bg-red-600/80";
  if (changePercent < 0) return "bg-red-900/60";
  return "bg-zinc-700";
}

export function HeatmapCell({ ticker, data }: HeatmapCellProps) {
  const colorClass = getColorClass(data?.change_percent);

  return (
    <div
      data-testid="heatmap-cell"
      className={`${colorClass} rounded p-2 text-center transition-colors duration-300`}
    >
      <span className="block text-xs font-bold text-zinc-100">{ticker}</span>
      {data ? (
        <>
          <span className="block text-sm font-mono text-white">
            {data.price.toFixed(2)}
          </span>
          <span
            className={`block text-xs font-mono ${
              data.change_percent >= 0 ? "text-green-300" : "text-red-300"
            }`}
          >
            {data.change_percent >= 0 ? "+" : ""}
            {data.change_percent.toFixed(2)}%
          </span>
        </>
      ) : (
        <span className="block text-xs text-zinc-500">--</span>
      )}
    </div>
  );
}
