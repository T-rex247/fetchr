"""
DeFiLlama API Client
FREE tier available
https://defillama.com/docs/api
"""

import httpx
from typing import Optional
from dataclasses import dataclass

BASE_URL = "https://api.llama.fi"
COINS_URL = "https://coins.llama.fi"

@dataclass
class DeFiLlamaResult:
    success: bool
    data: dict
    cost: float = 0.03  # Our markup
    source: str = "DeFiLlama"


class DeFiLlamaClient:
    def __init__(self):
        self.client = httpx.Client(timeout=30)
        self.cost_per_call = 0.03
    
    def get_protocols(self) -> DeFiLlamaResult:
        """Get all protocols with TVL."""
        try:
            response = self.client.get(f"{BASE_URL}/protocols")
            response.raise_for_status()
            protocols = response.json()
            
            # Return top 20 by TVL
            top_protocols = []
            for p in protocols[:20]:
                top_protocols.append({
                    "name": p.get("name"),
                    "symbol": p.get("symbol"),
                    "tvl": p.get("tvl"),
                    "chain": p.get("chain"),
                    "category": p.get("category"),
                    "change_1d": p.get("change_1d"),
                    "change_7d": p.get("change_7d"),
                })
            
            return DeFiLlamaResult(
                success=True,
                data={"protocols": top_protocols, "total": len(protocols)}
            )
        except Exception as e:
            return DeFiLlamaResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_protocol(self, protocol: str) -> DeFiLlamaResult:
        """Get detailed protocol data."""
        try:
            response = self.client.get(f"{BASE_URL}/protocol/{protocol}")
            response.raise_for_status()
            data = response.json()
            
            return DeFiLlamaResult(
                success=True,
                data={
                    "name": data.get("name"),
                    "symbol": data.get("symbol"),
                    "tvl": data.get("tvl"),
                    "chain": data.get("chain"),
                    "category": data.get("category"),
                    "chains": data.get("chains", []),
                    "description": data.get("description", "")[:500],
                    "url": data.get("url"),
                    "twitter": data.get("twitter"),
                }
            )
        except Exception as e:
            return DeFiLlamaResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_chain_tvl(self, chain: str) -> DeFiLlamaResult:
        """Get TVL for a specific chain."""
        try:
            response = self.client.get(f"{BASE_URL}/v2/chains")
            response.raise_for_status()
            chains = response.json()
            
            chain_data = None
            for c in chains:
                if c.get("name", "").lower() == chain.lower():
                    chain_data = c
                    break
            
            if chain_data:
                return DeFiLlamaResult(
                    success=True,
                    data={
                        "chain": chain_data.get("name"),
                        "tvl": chain_data.get("tvl"),
                        "tokenSymbol": chain_data.get("tokenSymbol"),
                    }
                )
            else:
                return DeFiLlamaResult(
                    success=False,
                    data={"error": f"Chain '{chain}' not found"}
                )
        except Exception as e:
            return DeFiLlamaResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_yields(self, chain: Optional[str] = None) -> DeFiLlamaResult:
        """Get yield/APY data for pools."""
        try:
            response = self.client.get("https://yields.llama.fi/pools")
            response.raise_for_status()
            data = response.json()
            
            pools = data.get("data", [])
            
            # Filter by chain if specified
            if chain:
                pools = [p for p in pools if p.get("chain", "").lower() == chain.lower()]
            
            # Sort by TVL and get top 20
            pools = sorted(pools, key=lambda x: x.get("tvlUsd", 0), reverse=True)[:20]
            
            result = []
            for p in pools:
                result.append({
                    "pool": p.get("pool"),
                    "project": p.get("project"),
                    "chain": p.get("chain"),
                    "symbol": p.get("symbol"),
                    "tvl_usd": p.get("tvlUsd"),
                    "apy": p.get("apy"),
                    "apy_base": p.get("apyBase"),
                    "apy_reward": p.get("apyReward"),
                })
            
            return DeFiLlamaResult(
                success=True,
                data={"pools": result, "chain_filter": chain}
            )
        except Exception as e:
            return DeFiLlamaResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_stablecoins(self) -> DeFiLlamaResult:
        """Get stablecoin market data."""
        try:
            response = self.client.get("https://stablecoins.llama.fi/stablecoins?includePrices=true")
            response.raise_for_status()
            data = response.json()
            
            stables = []
            for s in data.get("peggedAssets", [])[:15]:
                stables.append({
                    "name": s.get("name"),
                    "symbol": s.get("symbol"),
                    "circulating": s.get("circulating", {}).get("peggedUSD"),
                    "price": s.get("price"),
                })
            
            return DeFiLlamaResult(
                success=True,
                data={"stablecoins": stables}
            )
        except Exception as e:
            return DeFiLlamaResult(
                success=False,
                data={"error": str(e)}
            )


if __name__ == "__main__":
    client = DeFiLlamaClient()
    result = client.get_protocols()
    print(result)
