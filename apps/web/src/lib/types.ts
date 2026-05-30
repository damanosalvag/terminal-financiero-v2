export interface TickerData {
  price: number;
  open: number;
  high: number;
  low: number;
  volume: number;
  change: number;
  change_percent: number;
}

export type MarketPriceMap = Record<string, TickerData>;

export interface ScreenerMetric {
  ticker: string;
  metric_date: string;
  sector: string | null;
  pe_ratio: number | null;
  dcf_value: number | null;
  graham_value: number | null;
  eps: number | null;
  book_value: number | null;
  debt_to_equity: number | null;
  rsi: number | null;
  macd: number | null;
  macd_signal: number | null;
  adx: number | null;
  obv: number | null;
  mfi: number | null;
  vwap: number | null;
  stochastic_k: number | null;
  stochastic_d: number | null;
  wyckoff_phase: string | null;
}

export interface ScreenerFilters {
  sector: string | null;
  rsiMin: number | null;
  rsiMax: number | null;
  peMin: number | null;
  peMax: number | null;
}
