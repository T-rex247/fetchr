"""
CoinGecko API Client
FREE tier: 10K calls/month, 30 calls/min
https://docs.coingecko.com/
"""

import httpx
from typing import Optional
from dataclasses import dataclass

BASE_URL = "https://api.coingecko.com/api/v3"

@dataclass  
class CoinGeckoResult:
    success: bool
    data: dict
    cost: float = 0.05  # Our markup
    source: str = "CoinGecko"


class CoinGeckoClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = httpx.Client(timeout=30)
        self.api_key = api_key
        self.cost_per_call = 0.05
        
        # Use pro API if key provided
        self.base_url = "https://pro-api.coingecko.com/api/v3" if api_key else BASE_URL
        self.headers = {"x-cg-pro-api-key": api_key} if api_key else {}
    
    def get_price(self, coin_ids: list[str], vs_currencies: list[str] = ["usd"]) -> CoinGeckoResult:
        """Get current prices for coins."""
        try:
            response = self.client.get(
                f"{self.base_url}/simple/price",
                params={
                    "ids": ",".join(coin_ids),
                    "vs_currencies": ",".join(vs_currencies),
                    "include_24hr_change": True,
                    "include_market_cap": True,
                    "include_24hr_vol": True,
                },
                headers=self.headers
            )
            response.raise_for_status()
            
            return CoinGeckoResult(
                success=True,
                data=response.json()
            )
        except Exception as e:
            return CoinGeckoResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_coin_data(self, coin_id: str) -> CoinGeckoResult:
        """Get detailed coin data."""
        try:
            response = self.client.get(
                f"{self.base_url}/coins/{coin_id}",
                params={
                    "localization": False,
                    "tickers": False,
                    "market_data": True,
                    "community_data": True,
                    "developer_data": False,
                },
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            market = data.get("market_data", {})
            return CoinGeckoResult(
                success=True,
                data={
                    "id": data.get("id"),
                    "symbol": data.get("symbol"),
                    "name": data.get("name"),
                    "price_usd": market.get("current_price", {}).get("usd"),
                    "market_cap_usd": market.get("market_cap", {}).get("usd"),
                    "volume_24h_usd": market.get("total_volume", {}).get("usd"),
                    "price_change_24h": market.get("price_change_percentage_24h"),
                    "price_change_7d": market.get("price_change_percentage_7d"),
                    "price_change_30d": market.get("price_change_percentage_30d"),
                    "ath_usd": market.get("ath", {}).get("usd"),
                    "ath_change": market.get("ath_change_percentage", {}).get("usd"),
                    "circulating_supply": market.get("circulating_supply"),
                    "total_supply": market.get("total_supply"),
                }
            )
        except Exception as e:
            return CoinGeckoResult(
                success=False,
                data={"error": str(e)}
            )
    
    def search_coins(self, query: str) -> CoinGeckoResult:
        """Search for coins by name/symbol."""
        try:
            response = self.client.get(
                f"{self.base_url}/search",
                params={"query": query},
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            coins = []
            for coin in data.get("coins", [])[:10]:
                coins.append({
                    "id": coin.get("id"),
                    "symbol": coin.get("symbol"),
                    "name": coin.get("name"),
                    "market_cap_rank": coin.get("market_cap_rank"),
                })
            
            return CoinGeckoResult(
                success=True,
                data={"query": query, "results": coins}
            )
        except Exception as e:
            return CoinGeckoResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_trending(self) -> CoinGeckoResult:
        """Get trending coins."""
        try:
            response = self.client.get(
                f"{self.base_url}/search/trending",
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            trending = []
            for item in data.get("coins", []):
                coin = item.get("item", {})
                trending.append({
                    "id": coin.get("id"),
                    "symbol": coin.get("symbol"),
                    "name": coin.get("name"),
                    "market_cap_rank": coin.get("market_cap_rank"),
                    "price_btc": coin.get("price_btc"),
                })
            
            return CoinGeckoResult(
                success=True,
                data={"trending": trending}
            )
        except Exception as e:
            return CoinGeckoResult(
                success=False,
                data={"error": str(e)}
            )


if __name__ == "__main__":
    client = CoinGeckoClient()
    result = client.get_price(["bitcoin", "ethereum", "solana"])
    print(result)
