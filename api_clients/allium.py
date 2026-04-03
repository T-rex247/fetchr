"""
Allium API Client
Onchain data: wallet balances, transactions, token prices, PnL
"""

import os
import requests
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

# Load credentials
def get_api_key() -> str:
    """Load Allium API key from credentials file."""
    cred_file = os.path.expanduser("~/.allium/credentials")
    if os.path.exists(cred_file):
        with open(cred_file) as f:
            for line in f:
                if line.startswith("API_KEY="):
                    return line.strip().split("=", 1)[1]
    return os.getenv("ALLIUM_API_KEY", "")


@dataclass
class AlliumResponse:
    """Standardized response from Allium API."""
    success: bool
    data: Any
    error: Optional[str] = None


class AlliumClient:
    """Client for Allium blockchain data APIs."""
    
    BASE_URL = "https://api.allium.so/api/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or get_api_key()
        self.headers = {
            "Content-Type": "application/json",
            "X-API-KEY": self.api_key,
        }
    
    def _request(self, method: str, endpoint: str, data: Any = None) -> AlliumResponse:
        """Make API request."""
        url = f"{self.BASE_URL}{endpoint}"
        try:
            if method == "GET":
                resp = requests.get(url, headers=self.headers, params=data, timeout=30)
            else:
                resp = requests.post(url, headers=self.headers, json=data, timeout=30)
            
            if resp.status_code == 200:
                return AlliumResponse(success=True, data=resp.json())
            elif resp.status_code == 402:
                return AlliumResponse(success=False, data=None, error="Payment required (x402)")
            elif resp.status_code == 429:
                return AlliumResponse(success=False, data=None, error="Rate limited - try again")
            else:
                return AlliumResponse(success=False, data=None, error=f"HTTP {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            return AlliumResponse(success=False, data=None, error=str(e))
    
    # ===== PRICE APIs =====
    
    def get_token_price(self, token_address: str, chain: str = "ethereum") -> AlliumResponse:
        """Get current price for a token."""
        return self._request("POST", "/developer/prices", [
            {"token_address": token_address, "chain": chain}
        ])
    
    def get_prices(self, tokens: List[Dict[str, str]]) -> AlliumResponse:
        """Get prices for multiple tokens.
        
        Args:
            tokens: List of {"token_address": "0x...", "chain": "ethereum"}
        """
        return self._request("POST", "/developer/prices", tokens)
    
    def get_price_history(
        self, 
        token_address: str, 
        chain: str,
        start_timestamp: int,
        end_timestamp: int,
        granularity: str = "1d"
    ) -> AlliumResponse:
        """Get historical OHLCV data."""
        return self._request("POST", "/developer/prices/history", {
            "addresses": [{"token_address": token_address, "chain": chain}],
            "start_timestamp": start_timestamp,
            "end_timestamp": end_timestamp,
            "time_granularity": granularity,
        })
    
    # ===== WALLET APIs =====
    
    def get_wallet_balances(self, address: str, chain: str = "ethereum") -> AlliumResponse:
        """Get all token balances for a wallet."""
        return self._request("POST", "/developer/wallet/balances", {
            "address": address,
            "chain": chain,
        })
    
    def get_wallet_transactions(
        self, 
        address: str, 
        chain: str = "ethereum",
        limit: int = 50
    ) -> AlliumResponse:
        """Get transaction history for a wallet."""
        return self._request("POST", "/developer/wallet/transactions", {
            "address": address,
            "chain": chain,
            "limit": limit,
        })
    
    def get_wallet_pnl(self, address: str, chain: str = "ethereum") -> AlliumResponse:
        """Get profit/loss for a wallet."""
        return self._request("POST", "/developer/wallet/pnl", {
            "address": address,
            "chain": chain,
        })
    
    # ===== TOKEN APIs =====
    
    def search_tokens(self, query: str) -> AlliumResponse:
        """Search for tokens by name or symbol."""
        return self._request("GET", "/developer/tokens/search", {"query": query})
    
    def get_token_info(self, token_address: str, chain: str = "ethereum") -> AlliumResponse:
        """Get token metadata by address."""
        return self._request("POST", "/developer/tokens/chain-address", {
            "token_address": token_address,
            "chain": chain,
        })
    
    def list_tokens(self, chain: str = "ethereum", limit: int = 100) -> AlliumResponse:
        """List tokens on a chain."""
        return self._request("GET", "/developer/tokens", {"chain": chain, "limit": limit})
    
    # ===== HOLDINGS APIs =====
    
    def get_holdings(self, address: str, chain: str = "ethereum") -> AlliumResponse:
        """Get holdings with PnL calculations."""
        return self._request("POST", "/developer/holdings", {
            "address": address,
            "chain": chain,
        })
    
    # ===== EXPLORER (SQL) APIs =====
    
    def run_sql(self, query_id: str, sql: str, limit: int = 100) -> AlliumResponse:
        """Run custom SQL query (requires query_id from setup)."""
        return self._request("POST", f"/explorer/queries/{query_id}/run-async", {
            "config": {"sql": sql, "limit": limit}
        })


# Common token addresses for convenience
COMMON_TOKENS = {
    "ETH": {"address": "0x0000000000000000000000000000000000000000", "chain": "ethereum"},
    "WETH": {"address": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", "chain": "ethereum"},
    "USDC": {"address": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", "chain": "ethereum"},
    "USDC_BASE": {"address": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "chain": "base"},
    "SOL": {"address": "So11111111111111111111111111111111111111112", "chain": "solana"},
    "WBTC": {"address": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599", "chain": "ethereum"},
}


# Singleton client
_client = None

def get_client() -> AlliumClient:
    global _client
    if _client is None:
        _client = AlliumClient()
    return _client


if __name__ == "__main__":
    client = AlliumClient()
    
    # Test price
    print("Testing ETH price...")
    result = client.get_token_price(COMMON_TOKENS["ETH"]["address"], "ethereum")
    if result.success:
        price = result.data.get("items", [{}])[0].get("price", "N/A")
        print(f"ETH: ${price:,.2f}")
    else:
        print(f"Error: {result.error}")
    
    # Test wallet balances
    print("\nTesting wallet balances...")
    test_wallet = "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"  # vitalik.eth
    result = client.get_wallet_balances(test_wallet, "ethereum")
    if result.success:
        print(f"Found balances for {test_wallet[:10]}...")
    else:
        print(f"Error: {result.error}")
