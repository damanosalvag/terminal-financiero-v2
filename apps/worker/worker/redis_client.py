from __future__ import annotations

import json
from typing import Any

import redis


class RedisClient:
    def __init__(self, client: redis.Redis | None = None, url: str = "redis://localhost:6379") -> None:
        self._client = client or redis.Redis.from_url(url, decode_responses=True)

    @property
    def client(self) -> redis.Redis:
        return self._client

    def push_market_prices(self, prices: dict[str, dict[str, Any]]) -> int:
        if not prices:
            return 0
        pipeline = self._client.pipeline()
        for ticker, data in prices.items():
            key = f"market:price:{ticker}"
            pipeline.set(key, json.dumps(data))
        pipeline.execute()
        return len(prices)

    def get_market_price(self, ticker: str) -> dict[str, Any] | None:
        raw = self._client.get(f"market:price:{ticker}")
        if raw is None:
            return None
        return json.loads(raw)
