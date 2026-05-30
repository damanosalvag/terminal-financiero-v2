"use client";

import useSWR from "swr";

interface SentimentData {
  sentiment: "BULLISH" | "BEARISH" | "NEUTRAL";
  confidence_score: number;
  strategic_summary: string;
}

interface AIAssistantWidgetProps {
  ticker: string;
}

const fetcher = (url: string) =>
  fetch(url).then((r) => r.json() as Promise<SentimentData | null>);

function sentimentBorderClass(sentiment: string): string {
  switch (sentiment) {
    case "BULLISH":
      return "border-positive";
    case "BEARISH":
      return "border-negative";
    default:
      return "border-border-primary";
  }
}

function sentimentTextClass(sentiment: string): string {
  switch (sentiment) {
    case "BULLISH":
      return "text-positive";
    case "BEARISH":
      return "text-negative";
    default:
      return "text-text-secondary";
  }
}

export function AIAssistantWidget({ ticker }: AIAssistantWidgetProps) {
  const { data, error, isLoading } = useSWR<SentimentData | null>(
    `/api/ai/sentiment?ticker=${ticker}`,
    fetcher,
    { revalidateOnFocus: false, dedupingInterval: 60_000 }
  );

  if (isLoading) {
    return (
      <div
        data-testid="ai-widget"
        className="rounded-lg border border-border-primary bg-bg-surface p-4"
      >
        <p className="text-sm text-text-muted">Loading AI analysis…</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div
        data-testid="ai-widget-fallback"
        className="rounded-lg border border-border-subtle bg-bg-surface p-4"
      >
        <p className="text-sm text-text-muted">AI Analysis Unavailable</p>
      </div>
    );
  }

  return (
    <div
      data-testid="ai-widget"
      className={`rounded-lg border-2 bg-bg-surface p-4 ${sentimentBorderClass(data.sentiment)}`}
    >
      <div className="mb-2 flex items-center justify-between">
        <span
          data-testid="ai-sentiment"
          className={`text-sm font-bold ${sentimentTextClass(data.sentiment)}`}
        >
          {data.sentiment}
        </span>
        <span className="text-xs text-text-muted">
          Confidence: {data.confidence_score}%
        </span>
      </div>
      <p data-testid="ai-summary" className="text-sm text-text-secondary">
        {data.strategic_summary}
      </p>
    </div>
  );
}
