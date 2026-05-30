import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen } from "@testing-library/react";

vi.mock("swr", () => ({ default: vi.fn() }));

import useSWR from "swr";
import { AIAssistantWidget } from "./ai-assistant-widget";

function swrReturn(data: unknown, isLoading = false, error: Error | undefined = undefined) {
  return {
    data,
    error,
    isLoading,
    isValidating: false,
    mutate: vi.fn(),
  };
}

const BULLISH = {
  sentiment: "BULLISH" as const,
  confidence_score: 85,
  strategic_summary: "Strong momentum driven by earnings beat.",
};

const BEARISH = {
  sentiment: "BEARISH" as const,
  confidence_score: 35,
  strategic_summary: "Weak guidance and declining revenue.",
};

const NEUTRAL = {
  sentiment: "NEUTRAL" as const,
  confidence_score: 50,
  strategic_summary: "Mixed signals across multiple indicators.",
};

describe("AIAssistantWidget", () => {
  beforeEach(() => {
    vi.mocked(useSWR).mockReset();
  });

  it("renders BULLISH with border-positive class", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(BULLISH) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    const widget = screen.getByTestId("ai-widget");
    expect(widget.className).toContain("border-positive");
    expect(widget.className).not.toContain("border-negative");
  });

  it("renders BULLISH sentiment text with text-positive class", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(BULLISH) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    const label = screen.getByTestId("ai-sentiment");
    expect(label.textContent).toBe("BULLISH");
    expect(label.className).toContain("text-positive");
  });

  it("renders BEARISH with border-negative class", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(BEARISH) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="TSLA" />);
    const widget = screen.getByTestId("ai-widget");
    expect(widget.className).toContain("border-negative");
  });

  it("renders BEARISH sentiment text with text-negative class", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(BEARISH) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="TSLA" />);
    const label = screen.getByTestId("ai-sentiment");
    expect(label.textContent).toBe("BEARISH");
    expect(label.className).toContain("text-negative");
  });

  it("renders NEUTRAL with default border", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(NEUTRAL) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="MSFT" />);
    const widget = screen.getByTestId("ai-widget");
    expect(widget.className).toContain("border-border-primary");
  });

  it("displays confidence score", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(BULLISH) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    expect(screen.getByText("Confidence: 85%")).toBeInTheDocument();
  });

  it("displays strategic summary", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(BULLISH) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    const summary = screen.getByTestId("ai-summary");
    expect(summary.textContent).toBe(BULLISH.strategic_summary);
  });

  it("renders fallback when data is null", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(null) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    const fallback = screen.getByTestId("ai-widget-fallback");
    expect(fallback).toBeInTheDocument();
    expect(screen.getByText("AI Analysis Unavailable")).toBeInTheDocument();
  });

  it("renders fallback on error", () => {
    vi.mocked(useSWR).mockReturnValue(
      swrReturn(null, false, new Error("Network")) as ReturnType<typeof useSWR>
    );
    render(<AIAssistantWidget ticker="AAPL" />);
    expect(screen.getByTestId("ai-widget-fallback")).toBeInTheDocument();
  });

  it("renders loading state", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(undefined, true) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    expect(screen.getByText("Loading AI analysis…")).toBeInTheDocument();
  });

  it("does not break layout when data is undefined", () => {
    vi.mocked(useSWR).mockReturnValue(swrReturn(undefined) as ReturnType<typeof useSWR>);
    render(<AIAssistantWidget ticker="AAPL" />);
    expect(screen.getByTestId("ai-widget-fallback")).toBeInTheDocument();
  });
});
