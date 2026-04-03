"""
Real API integrations for fetchr.
These fetch actual data from live sources.
"""

import httpx
import os
from typing import Optional, Dict, Any
from datetime import datetime

# API Keys (from env)
SEC_API_KEY = os.getenv("SEC_API_KEY", "")
COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")
ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", "")
NEWSDATA_KEY = os.getenv("NEWSDATA_KEY", "")


class PolymarketAPI:
    """
    Polymarket - FREE, no auth required
    Docs: https://docs.polymarket.com
    """
    BASE_URL = "https://gamma-api.polymarket.com"
    COST_PER_CALL = 0.00  # Free, but we charge for aggregation
    FETCHR_PRICE = 0.10
    
    @staticmethod
    async def get_markets(query: str = "", limit: int = 10) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                # Search events
                params = {"limit": limit}
                if query:
                    params["title_contains"] = query
                
                response = await client.get(
                    f"{PolymarketAPI.BASE_URL}/events",
                    params=params,
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "source": "Polymarket",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": PolymarketAPI.FETCHR_PRICE,
                        "data": data
                    }
                else:
                    return {"error": f"Polymarket API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"Polymarket fetch failed: {str(e)}"}


class KalshiAPI:
    """
    Kalshi - Public market data is free
    Docs: https://docs.kalshi.com
    """
    BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
    COST_PER_CALL = 0.00
    FETCHR_PRICE = 0.10
    
    @staticmethod
    async def get_markets(query: str = "", limit: int = 10) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{KalshiAPI.BASE_URL}/markets",
                    params={"limit": limit, "status": "open"},
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    # Filter by query if provided
                    if query:
                        markets = data.get("markets", [])
                        filtered = [m for m in markets if query.lower() in m.get("title", "").lower()]
                        data["markets"] = filtered[:limit]
                    
                    return {
                        "source": "Kalshi",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": KalshiAPI.FETCHR_PRICE,
                        "data": data
                    }
                else:
                    return {"error": f"Kalshi API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"Kalshi fetch failed: {str(e)}"}


class CoinGeckoAPI:
    """
    CoinGecko - Free tier: 10K calls/month
    Docs: https://docs.coingecko.com
    Cost: $0.00026/call at paid tier
    """
    BASE_URL = "https://api.coingecko.com/api/v3"
    PRO_URL = "https://pro-api.coingecko.com/api/v3"
    COST_PER_CALL = 0.00026
    FETCHR_PRICE = 0.08
    
    @staticmethod
    async def get_token_data(token_id: str) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                # Use free API for demo, pro for production
                base = CoinGeckoAPI.PRO_URL if COINGECKO_API_KEY else CoinGeckoAPI.BASE_URL
                headers = {"x-cg-pro-api-key": COINGECKO_API_KEY} if COINGECKO_API_KEY else {}
                
                response = await client.get(
                    f"{base}/coins/{token_id}",
                    params={
                        "localization": "false",
                        "tickers": "true",
                        "market_data": "true",
                        "community_data": "true",
                        "developer_data": "false"
                    },
                    headers=headers,
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "source": "CoinGecko",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": CoinGeckoAPI.FETCHR_PRICE,
                        "data": {
                            "id": data.get("id"),
                            "symbol": data.get("symbol"),
                            "name": data.get("name"),
                            "market_data": data.get("market_data", {}),
                            "community_data": data.get("community_data", {})
                        }
                    }
                else:
                    return {"error": f"CoinGecko API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"CoinGecko fetch failed: {str(e)}"}


class DeFiLlamaAPI:
    """
    DeFiLlama - Free tier available
    Docs: https://api-docs.defillama.com
    """
    BASE_URL = "https://api.llama.fi"
    COST_PER_CALL = 0.00005
    FETCHR_PRICE = 0.05
    
    @staticmethod
    async def get_protocol_tvl(protocol: str) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{DeFiLlamaAPI.BASE_URL}/protocol/{protocol}",
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "source": "DeFiLlama",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": DeFiLlamaAPI.FETCHR_PRICE,
                        "data": {
                            "name": data.get("name"),
                            "symbol": data.get("symbol"),
                            "tvl": data.get("tvl"),
                            "chain_tvls": data.get("chainTvls", {}),
                            "mcap": data.get("mcap")
                        }
                    }
                else:
                    return {"error": f"DeFiLlama API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"DeFiLlama fetch failed: {str(e)}"}
    
    @staticmethod
    async def get_yields() -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{DeFiLlamaAPI.BASE_URL}/pools",
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    # Get top 20 by TVL
                    pools = sorted(data.get("data", []), key=lambda x: x.get("tvlUsd", 0), reverse=True)[:20]
                    return {
                        "source": "DeFiLlama Yields",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": DeFiLlamaAPI.FETCHR_PRICE,
                        "data": pools
                    }
                else:
                    return {"error": f"DeFiLlama API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"DeFiLlama fetch failed: {str(e)}"}


class SECEdgarAPI:
    """
    SEC EDGAR - Official free API
    Docs: https://www.sec.gov/edgar/sec-api-documentation
    Rate limit: 10 requests/second
    """
    BASE_URL = "https://data.sec.gov"
    COST_PER_CALL = 0.00
    FETCHR_PRICE = 0.05  # We add value via parsing
    
    @staticmethod
    async def get_company_filings(ticker: str) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                # First get CIK from ticker
                # SEC requires User-Agent header
                headers = {
                    "User-Agent": "fetchr research@fetchr.ai"
                }
                
                # Get company tickers mapping
                tickers_response = await client.get(
                    "https://www.sec.gov/files/company_tickers.json",
                    headers=headers,
                    timeout=30
                )
                
                if tickers_response.status_code != 200:
                    return {"error": "Failed to get ticker mapping"}
                
                tickers_data = tickers_response.json()
                
                # Find CIK for ticker
                cik = None
                for entry in tickers_data.values():
                    if entry.get("ticker", "").upper() == ticker.upper():
                        cik = str(entry.get("cik_str")).zfill(10)
                        break
                
                if not cik:
                    return {"error": f"Ticker {ticker} not found"}
                
                # Get filings
                filings_response = await client.get(
                    f"{SECEdgarAPI.BASE_URL}/submissions/CIK{cik}.json",
                    headers=headers,
                    timeout=30
                )
                
                if filings_response.status_code == 200:
                    data = filings_response.json()
                    recent = data.get("filings", {}).get("recent", {})
                    
                    # Get last 10 filings
                    filings = []
                    forms = recent.get("form", [])[:10]
                    dates = recent.get("filingDate", [])[:10]
                    descriptions = recent.get("primaryDocument", [])[:10]
                    
                    for i in range(min(10, len(forms))):
                        filings.append({
                            "form": forms[i] if i < len(forms) else "",
                            "date": dates[i] if i < len(dates) else "",
                            "document": descriptions[i] if i < len(descriptions) else ""
                        })
                    
                    return {
                        "source": "SEC EDGAR",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": SECEdgarAPI.FETCHR_PRICE,
                        "data": {
                            "company": data.get("name"),
                            "cik": cik,
                            "ticker": ticker.upper(),
                            "sic": data.get("sic"),
                            "sic_description": data.get("sicDescription"),
                            "recent_filings": filings
                        }
                    }
                else:
                    return {"error": f"SEC EDGAR API error: {filings_response.status_code}"}
            except Exception as e:
                return {"error": f"SEC EDGAR fetch failed: {str(e)}"}


class AlphaVantageAPI:
    """
    Alpha Vantage - Stock market data
    Free: 25 calls/day, Paid: $50+/month
    """
    BASE_URL = "https://www.alphavantage.co/query"
    COST_PER_CALL = 0.002
    FETCHR_PRICE = 0.10
    
    @staticmethod
    async def get_stock_quote(symbol: str) -> Dict[str, Any]:
        if not ALPHA_VANTAGE_KEY:
            return {"error": "Alpha Vantage API key not configured"}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    AlphaVantageAPI.BASE_URL,
                    params={
                        "function": "GLOBAL_QUOTE",
                        "symbol": symbol,
                        "apikey": ALPHA_VANTAGE_KEY
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    quote = data.get("Global Quote", {})
                    
                    return {
                        "source": "Alpha Vantage",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": AlphaVantageAPI.FETCHR_PRICE,
                        "data": {
                            "symbol": quote.get("01. symbol"),
                            "price": quote.get("05. price"),
                            "change": quote.get("09. change"),
                            "change_percent": quote.get("10. change percent"),
                            "volume": quote.get("06. volume"),
                            "latest_trading_day": quote.get("07. latest trading day")
                        }
                    }
                else:
                    return {"error": f"Alpha Vantage API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"Alpha Vantage fetch failed: {str(e)}"}
    
    @staticmethod
    async def get_company_overview(symbol: str) -> Dict[str, Any]:
        if not ALPHA_VANTAGE_KEY:
            return {"error": "Alpha Vantage API key not configured"}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    AlphaVantageAPI.BASE_URL,
                    params={
                        "function": "OVERVIEW",
                        "symbol": symbol,
                        "apikey": ALPHA_VANTAGE_KEY
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    return {
                        "source": "Alpha Vantage",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": AlphaVantageAPI.FETCHR_PRICE,
                        "data": {
                            "symbol": data.get("Symbol"),
                            "name": data.get("Name"),
                            "sector": data.get("Sector"),
                            "industry": data.get("Industry"),
                            "market_cap": data.get("MarketCapitalization"),
                            "pe_ratio": data.get("PERatio"),
                            "dividend_yield": data.get("DividendYield"),
                            "52_week_high": data.get("52WeekHigh"),
                            "52_week_low": data.get("52WeekLow"),
                            "analyst_target": data.get("AnalystTargetPrice")
                        }
                    }
                else:
                    return {"error": f"Alpha Vantage API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"Alpha Vantage fetch failed: {str(e)}"}


class NewsDataAPI:
    """
    NewsData.io - News API
    Cost: $0.006/credit (50 articles per credit)
    """
    BASE_URL = "https://newsdata.io/api/1"
    COST_PER_CALL = 0.006
    FETCHR_PRICE = 0.15
    
    @staticmethod
    async def get_news(query: str, limit: int = 10) -> Dict[str, Any]:
        if not NEWSDATA_KEY:
            return {"error": "NewsData API key not configured"}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{NewsDataAPI.BASE_URL}/news",
                    params={
                        "apikey": NEWSDATA_KEY,
                        "q": query,
                        "language": "en",
                        "size": min(limit, 50)
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    articles = data.get("results", [])
                    
                    return {
                        "source": "NewsData.io",
                        "fetched_at": datetime.utcnow().isoformat(),
                        "cost": NewsDataAPI.FETCHR_PRICE,
                        "data": {
                            "total_results": data.get("totalResults"),
                            "articles": [
                                {
                                    "title": a.get("title"),
                                    "description": a.get("description"),
                                    "source": a.get("source_id"),
                                    "published": a.get("pubDate"),
                                    "link": a.get("link")
                                }
                                for a in articles
                            ]
                        }
                    }
                else:
                    return {"error": f"NewsData API error: {response.status_code}"}
            except Exception as e:
                return {"error": f"NewsData fetch failed: {str(e)}"}


# Data source registry
DATA_SOURCES = {
    "polymarket": {
        "name": "Polymarket",
        "category": "Prediction Markets",
        "price": PolymarketAPI.FETCHR_PRICE,
        "description": "Live prediction market odds and volume",
        "api": PolymarketAPI
    },
    "kalshi": {
        "name": "Kalshi",
        "category": "Prediction Markets", 
        "price": KalshiAPI.FETCHR_PRICE,
        "description": "Regulated prediction market data",
        "api": KalshiAPI
    },
    "coingecko": {
        "name": "CoinGecko",
        "category": "Crypto",
        "price": CoinGeckoAPI.FETCHR_PRICE,
        "description": "Token prices, market data, community stats",
        "api": CoinGeckoAPI
    },
    "defillama": {
        "name": "DeFiLlama",
        "category": "DeFi",
        "price": DeFiLlamaAPI.FETCHR_PRICE,
        "description": "Protocol TVL, yields, chain data",
        "api": DeFiLlamaAPI
    },
    "sec_edgar": {
        "name": "SEC EDGAR",
        "category": "Business/SEC",
        "price": SECEdgarAPI.FETCHR_PRICE,
        "description": "Company filings, 10-K, 10-Q, 8-K",
        "api": SECEdgarAPI
    },
    "alpha_vantage": {
        "name": "Alpha Vantage",
        "category": "Stock Market",
        "price": AlphaVantageAPI.FETCHR_PRICE,
        "description": "Stock quotes, company fundamentals",
        "api": AlphaVantageAPI
    },
    "newsdata": {
        "name": "NewsData.io",
        "category": "News",
        "price": NewsDataAPI.FETCHR_PRICE,
        "description": "Breaking news and articles",
        "api": NewsDataAPI
    }
}
