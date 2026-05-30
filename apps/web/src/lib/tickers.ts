export const BATCH_SIZE = 50;

export const INDEX_TICKERS: Record<string, string[]> = {
  DJIA: [
    "AAPL","AMGN","AXP","BA","CAT","CRM","CSCO","CVX","DIS","DOW",
    "GS","HD","HON","IBM","INTC","JNJ","JPM","KO","MCD","MMM",
    "MRK","MSFT","NKE","PG","TRV","UNH","V","VZ","WBA","WMT",
  ],
  NASDAQ: [
    "AAPL","MSFT","AMZN","GOOGL","META","TSLA","NVDA","AVGO","ADBE","COST",
    "PEP","CSCO","CMCSA","NFLX","AMD","INTC","QCOM","TXN","INTU","AMAT",
    "ISRG","BKNG","ADP","MDLZ","ADI","REGN","VRTX","LRCX","MRVL","KLAC",
    "PANW","SNPS","CDNS","CRWD","ORLY","FTNT","DXCM","MCHP","KDP","CTAS",
    "ODFL","PCAR","CPRT","FANG","ON","FAST","MRNA","BKR","CEG","DASH",
  ],
  SP500: [
    "AAPL","MSFT","AMZN","NVDA","GOOGL","META","TSLA","AVGO","JPM","UNH",
    "LLY","XOM","V","PG","JNJ","MA","HD","MRK","ABBV","KO",
    "PFE","BAC","WMT","ACN","TMO","LIN","ABT","PM","NEE","RTX",
    "SPGI","LOW","MS","GE","BLK","AMT","C","PLD","SCHW","ADP",
    "MMC","SYK","TJX","CI","BSX","GILD","MO","CME","BDX","SO",
    "ICE","DUK","CL","FDX","EMR","NSC","PNC","APD","SHW","WM",
  ],
  RUSSELL1000: [
    "PLTR","MELI","COIN","SQ","SHOP","RBLX","DDOG","SNOW","NET","ABNB",
    "UBER","PINS","SNAP","ROKU","BILL","MDB","HUBS","TWLO","PATH","APP",
    "DUOL","TOST","DOCS","QLYS","TENB","SMCI","TTD","ZS","WDAY","MNST",
  ],
};

function deduplicateTickers(): string[] {
  const seen = new Set<string>();
  const result: string[] = [];
  const order: Array<keyof typeof INDEX_TICKERS> = [
    "DJIA",
    "SP500",
    "NASDAQ",
    "RUSSELL1000",
  ];
  for (const index of order) {
    for (const ticker of INDEX_TICKERS[index]) {
      if (!seen.has(ticker)) {
        seen.add(ticker);
        result.push(ticker);
      }
    }
  }
  return result;
}

export const ALL_TICKERS: string[] = deduplicateTickers();
