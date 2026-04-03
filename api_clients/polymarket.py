"""
Polymarket API Client
FREE - No API key required
https://docs.polymarket.com/
"""

import httpx
from typing import Optional
from dataclasses import dataclass

BASE_URL = "https://gamma-api.polymarket.com"

@dataclass
class PolymarketResult:
    success: bool
    data: dict
    cost: float = 0.10  # Our markup (free API)
    source: str = "Polymarket"


class PolymarketClient:
    def __init__(self):
        self.client = httpx.Client(timeout=30)
        self.cost_per_call = 0.10  # What we charge users
    
    def search_markets(self, query: str, limit: int = 10) -> PolymarketResult:
        """Search for prediction markets by keyword."""
        try:
            response = self.client.get(
                f"{BASE_URL}/events",
                params={
                    "limit": limit,
                    "active": True,
                    "closed": False,
                }
            )
            response.raise_for_status()
            events = response.json()
            
            # Filter by query
            filtered = []
            query_lower = query.lower()
            for event in events:
                title = event.get("title", "").lower()
                description = event.get("description", "").lower()
                if query_lower in title or query_lower in description:
                    filtered.append({
                        "id": event.get("id"),
                        "title": event.get("title"),
                        "description": event.get("description", "")[:200],
                        "markets": self._extract_markets(event),
                        "volume": event.get("volume", 0),
                        "liquidity": event.get("liquidity", 0),
                    })
            
            return PolymarketResult(
                success=True,
                data={
                    "query": query,
                    "results": filtered[:limit],
                    "total": len(filtered)
                }
            )
        except Exception as e:
            return PolymarketResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_market(self, market_id: str) -> PolymarketResult:
        """Get detailed market data."""
        try:
            response = self.client.get(f"{BASE_URL}/markets/{market_id}")
            response.raise_for_status()
            market = response.json()
            
            return PolymarketResult(
                success=True,
                data={
                    "id": market.get("id"),
                    "question": market.get("question"),
                    "outcomes": market.get("outcomes", []),
                    "outcomePrices": market.get("outcomePrices", []),
                    "volume": market.get("volume", 0),
                    "liquidity": market.get("liquidity", 0),
                    "endDate": market.get("endDate"),
                }
            )
        except Exception as e:
            return PolymarketResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_trending(self, limit: int = 10) -> PolymarketResult:
        """Get trending/popular markets."""
        try:
            response = self.client.get(
                f"{BASE_URL}/events",
                params={
                    "limit": limit,
                    "active": True,
                    "order": "volume",
                    "ascending": False,
                }
            )
            response.raise_for_status()
            events = response.json()
            
            trending = []
            for event in events[:limit]:
                trending.append({
                    "id": event.get("id"),
                    "title": event.get("title"),
                    "volume": event.get("volume", 0),
                    "markets": self._extract_markets(event),
                })
            
            return PolymarketResult(
                success=True,
                data={
                    "trending": trending,
                    "count": len(trending)
                }
            )
        except Exception as e:
            return PolymarketResult(
                success=False,
                data={"error": str(e)}
            )
    
    def _extract_markets(self, event: dict) -> list:
        """Extract market odds from event."""
        markets = event.get("markets", [])
        result = []
        for m in markets[:5]:  # Limit to 5 outcomes
            result.append({
                "question": m.get("question", ""),
                "outcomePrices": m.get("outcomePrices", []),
                "volume": m.get("volume", 0),
            })
        return result


# Quick test
if __name__ == "__main__":
    client = PolymarketClient()
    result = client.get_trending(5)
    print(result)
