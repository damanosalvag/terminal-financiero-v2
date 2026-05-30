"use client";

import useSWR from "swr";
import { isMarketOpen } from "@/lib/market-hours";
import type { MarketPriceMap } from "@/lib/types";

const fetcher = (url: string): Promise<MarketPriceMap> =>
  fetch(url).then((r) => r.json());

export function useLiveMarketData(
  tickers: string[],
  options?: { forcePolling?: boolean }
) {
  const query = tickers.join(",");
  const shouldPoll = options?.forcePolling || isMarketOpen();

  const { data, error, isLoading } = useSWR<MarketPriceMap>(
    tickers.length > 0 ? `/api/market/live?tickers=${query}` : null,
    fetcher,
    {
      refreshInterval: shouldPoll ? 10_000 : 0,
      revalidateOnFocus: false,
      dedupingInterval: 5_000,
    }
  );

  return { data, error, isLoading };
}
