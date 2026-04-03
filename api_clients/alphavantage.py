"""
Alpha Vantage API Client
FREE tier: 25 calls/day
https://www.alphavantage.co/documentation/
"""

import httpx
import os
from typing import Optional
from dataclasses import dataclass

BASE_URL = "https://www.alphavantage.co/query"

@dataclass
class AlphaVantageResult:
    success: bool
    data: dict
    cost: float = 0.10  # Our markup
    source: str = "Alpha Vantage"


class AlphaVantageClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = httpx.Client(timeout=30)
        self.api_key = api_key or os.getenv("ALPHA_VANTAGE_API_KEY", "demo")
        self.cost_per_call = 0.10
    
    def get_quote(self, symbol: str) -> AlphaVantageResult:
        """Get current stock quote."""
        try:
            response = self.client.get(
                BASE_URL,
                params={
                    "function": "GLOBAL_QUOTE",
                    "symbol": symbol,
                    "apikey": self.api_key,
                }
            )
            response.raise_for_status()
            data = response.json()
            
            quote = data.get("Global Quote", {})
            if not quote:
                return AlphaVantageResult(
                    success=False,
                    data={"error": "No data found or rate limited"}
                )
            
            return AlphaVantageResult(
                success=True,
                data={
                    "symbol": quote.get("01. symbol"),
                    "price": float(quote.get("05. price", 0)),
                    "change": float(quote.get("09. change", 0)),
                    "change_percent": quote.get("10. change percent", "").replace("%", ""),
                    "volume": int(quote.get("06. volume", 0)),
                    "latest_trading_day": quote.get("07. latest trading day"),
                    "previous_close": float(quote.get("08. previous close", 0)),
                    "open": float(quote.get("02. open", 0)),
                    "high": float(quote.get("03. high", 0)),
                    "low": float(quote.get("04. low", 0)),
                }
            )
        except Exception as e:
            return AlphaVantageResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_overview(self, symbol: str) -> AlphaVantageResult:
        """Get company overview/fundamentals."""
        try:
            response = self.client.get(
                BASE_URL,
                params={
                    "function": "OVERVIEW",
                    "symbol": symbol,
                    "apikey": self.api_key,
                }
            )
            response.raise_for_status()
            data = response.json()
            
            if not data or "Symbol" not in data:
                return AlphaVantageResult(
                    success=False,
                    data={"error": "No data found or rate limited"}
                )
            
            return AlphaVantageResult(
                success=True,
                data={
                    "symbol": data.get("Symbol"),
                    "name": data.get("Name"),
                    "description": data.get("Description", "")[:500],
                    "sector": data.get("Sector"),
                    "industry": data.get("Industry"),
                    "market_cap": data.get("MarketCapitalization"),
                    "pe_ratio": data.get("PERatio"),
                    "eps": data.get("EPS"),
                    "dividend_yield": data.get("DividendYield"),
                    "52_week_high": data.get("52WeekHigh"),
                    "52_week_low": data.get("52WeekLow"),
                    "revenue_ttm": data.get("RevenueTTM"),
                    "profit_margin": data.get("ProfitMargin"),
                }
            )
        except Exception as e:
            return AlphaVantageResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_income_statement(self, symbol: str) -> AlphaVantageResult:
        """Get income statement data."""
        try:
            response = self.client.get(
                BASE_URL,
                params={
                    "function": "INCOME_STATEMENT",
                    "symbol": symbol,
                    "apikey": self.api_key,
                }
            )
            response.raise_for_status()
            data = response.json()
            
            annual = data.get("annualReports", [])
            if not annual:
                return AlphaVantageResult(
                    success=False,
                    data={"error": "No data found or rate limited"}
                )
            
            # Get last 3 years
            reports = []
            for r in annual[:3]:
                reports.append({
                    "fiscal_year": r.get("fiscalDateEnding"),
                    "total_revenue": r.get("totalRevenue"),
                    "gross_profit": r.get("grossProfit"),
                    "operating_income": r.get("operatingIncome"),
                    "net_income": r.get("netIncome"),
                    "ebitda": r.get("ebitda"),
                })
            
            return AlphaVantageResult(
                success=True,
                data={
                    "symbol": symbol,
                    "annual_reports": reports,
                }
            )
        except Exception as e:
            return AlphaVantageResult(
                success=False,
                data={"error": str(e)}
            )
    
    def search_symbols(self, keywords: str) -> AlphaVantageResult:
        """Search for stock symbols."""
        try:
            response = self.client.get(
                BASE_URL,
                params={
                    "function": "SYMBOL_SEARCH",
                    "keywords": keywords,
                    "apikey": self.api_key,
                }
            )
            response.raise_for_status()
            data = response.json()
            
            matches = data.get("bestMatches", [])
            results = []
            for m in matches[:10]:
                results.append({
                    "symbol": m.get("1. symbol"),
                    "name": m.get("2. name"),
                    "type": m.get("3. type"),
                    "region": m.get("4. region"),
                })
            
            return AlphaVantageResult(
                success=True,
                data={"query": keywords, "results": results}
            )
        except Exception as e:
            return AlphaVantageResult(
                success=False,
                data={"error": str(e)}
            )


if __name__ == "__main__":
    client = AlphaVantageClient()
    result = client.get_quote("AAPL")
    print(result)
