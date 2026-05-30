import { NextRequest, NextResponse } from "next/server";
import { redis } from "@/lib/redis";
import type { MarketPriceMap, TickerData } from "@/lib/types";

export async function GET(request: NextRequest) {
  const raw = request.nextUrl.searchParams.get("tickers");

  if (!raw) {
    return NextResponse.json(
      { error: "Missing tickers query parameter" },
      { status: 400 }
    );
  }

  const tickers = raw
    .split(",")
    .map((t) => t.trim().toUpperCase())
    .filter(Boolean);

  if (tickers.length === 0) {
    return NextResponse.json({});
  }

  const keys = tickers.map((t) => `market:price:${t}`);
  const values = await redis.mget<(TickerData | null)[]>(...keys);

  const result: MarketPriceMap = {};
  tickers.forEach((ticker, i) => {
    if (values[i] !== null && values[i] !== undefined) {
      result[ticker] = values[i] as TickerData;
    }
  });

  return NextResponse.json(result);
}
