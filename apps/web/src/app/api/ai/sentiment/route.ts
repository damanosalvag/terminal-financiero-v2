import { NextRequest, NextResponse } from "next/server";
import { redis } from "@/lib/redis";

export interface SentimentResponse {
  sentiment: "BULLISH" | "BEARISH" | "NEUTRAL";
  confidence_score: number;
  strategic_summary: string;
}

export async function GET(request: NextRequest) {
  const ticker = request.nextUrl.searchParams.get("ticker");

  if (!ticker) {
    return NextResponse.json(
      { error: "Missing ticker query parameter" },
      { status: 400 }
    );
  }

  try {
    const raw = await redis.get<SentimentResponse>(
      `market:sentiment:${ticker.toUpperCase()}`
    );

    if (!raw) {
      return NextResponse.json(null);
    }

    return NextResponse.json(raw);
  } catch {
    return NextResponse.json(null);
  }
}
