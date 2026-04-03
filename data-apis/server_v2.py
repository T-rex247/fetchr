"""
fetchr Data API Server v2
Real API integrations with x402 payment wrapper.
"""

from fastapi import FastAPI, HTTPException, Header, Request, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import json
from datetime import datetime
import hashlib
import asyncio
from typing import List, Optional

from real_apis import (
    DATA_SOURCES,
    PolymarketAPI,
    KalshiAPI, 
    CoinGeckoAPI,
    DeFiLlamaAPI,
    SECEdgarAPI,
    AlphaVantageAPI,
    NewsDataAPI
)

app = FastAPI(
    title="fetchr API",
    description="Data marketplace with x402 micropayments",
    version="2.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Payment tracking (in production, use OWS)
paid_requests = set()
user_balances = {}  # user_id -> balance


def generate_payment_request(sources: List[str], query: str) -> dict:
    """Generate x402 payment request for selected sources."""
    total_cost = sum(DATA_SOURCES[s]["price"] for s in sources if s in DATA_SOURCES)
    payment_id = hashlib.sha256(
        f"{','.join(sources)}:{query}:{datetime.now().isoformat()}".encode()
    ).hexdigest()[:16]
    
    return {
        "payment_id": payment_id,
        "amount": f"{total_cost:.2f}",
        "currency": "USDC",
        "chain": "solana",
        "recipient": "fetchr-treasury.sol",
        "sources": sources,
        "breakdown": {s: DATA_SOURCES[s]["price"] for s in sources if s in DATA_SOURCES},
        "expires_at": "2026-04-02T12:00:00Z",
        "x402": {
            "version": "1.0",
            "accepts": ["solana/usdc", "base/usdc"]
        }
    }


# ============================================
# DATA SOURCE CATALOG
# ============================================

@app.get("/api/v2/sources")
async def list_sources():
    """List all available data sources with pricing."""
    return {
        "sources": [
            {
                "id": source_id,
                "name": info["name"],
                "category": info["category"],
                "price": info["price"],
                "description": info["description"]
            }
            for source_id, info in DATA_SOURCES.items()
        ],
        "categories": list(set(info["category"] for info in DATA_SOURCES.values()))
    }


# ============================================
# UNIFIED QUERY ENDPOINT
# ============================================

@app.post("/api/v2/query")
async def query_sources(request: Request):
    """
    Main query endpoint. User selects sources and query.
    Returns 402 if not paid, data if paid.
    """
    body = await request.json()
    sources = body.get("sources", [])
    query = body.get("query", "")
    payment_id = body.get("payment_id")
    
    if not sources:
        return JSONResponse(
            status_code=400,
            content={"error": "No sources selected"}
        )
    
    # Validate sources
    invalid = [s for s in sources if s not in DATA_SOURCES]
    if invalid:
        return JSONResponse(
            status_code=400,
            content={"error": f"Invalid sources: {invalid}"}
        )
    
    # Check payment
    if payment_id not in paid_requests:
        payment = generate_payment_request(sources, query)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "message": f"Query requires payment of ${payment['amount']} USDC",
                "payment": payment,
                "sources_requested": sources,
                "query": query
            },
            headers={
                "X-Payment-Required": "true",
                "X-Payment-Amount": payment["amount"],
                "X-Payment-Currency": "USDC"
            }
        )
    
    # Fetch data from all sources
    results = {}
    total_cost = 0
    
    for source_id in sources:
        source = DATA_SOURCES[source_id]
        api = source["api"]
        
        try:
            if source_id == "polymarket":
                data = await api.get_markets(query)
            elif source_id == "kalshi":
                data = await api.get_markets(query)
            elif source_id == "coingecko":
                # Extract token from query
                token = query.lower().replace(" ", "-")
                data = await api.get_token_data(token)
            elif source_id == "defillama":
                protocol = query.lower().replace(" ", "-")
                data = await api.get_protocol_tvl(protocol)
            elif source_id == "sec_edgar":
                # Extract ticker from query
                words = query.upper().split()
                ticker = words[0] if words else "AAPL"
                data = await api.get_company_filings(ticker)
            elif source_id == "alpha_vantage":
                words = query.upper().split()
                symbol = words[0] if words else "AAPL"
                data = await api.get_stock_quote(symbol)
            elif source_id == "newsdata":
                data = await api.get_news(query)
            else:
                data = {"error": f"Unknown source: {source_id}"}
            
            results[source_id] = data
            total_cost += source["price"]
            
        except Exception as e:
            results[source_id] = {"error": str(e)}
    
    return {
        "status": "success",
        "query": query,
        "total_cost": f"${total_cost:.2f}",
        "sources_queried": len(sources),
        "results": results,
        "fetched_at": datetime.utcnow().isoformat()
    }


# ============================================
# INDIVIDUAL SOURCE ENDPOINTS
# ============================================

@app.get("/api/v2/prediction-markets")
async def prediction_markets(
    query: str = Query(default=""),
    sources: str = Query(default="polymarket,kalshi"),
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """Get prediction market data from Polymarket and/or Kalshi."""
    source_list = [s.strip() for s in sources.split(",")]
    
    if x_payment_id not in paid_requests:
        payment = generate_payment_request(source_list, query)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "payment": payment
            }
        )
    
    results = {}
    
    if "polymarket" in source_list:
        results["polymarket"] = await PolymarketAPI.get_markets(query)
    if "kalshi" in source_list:
        results["kalshi"] = await KalshiAPI.get_markets(query)
    
    return {"status": "success", "data": results}


@app.get("/api/v2/crypto")
async def crypto_data(
    token: str = Query(...),
    sources: str = Query(default="coingecko,defillama"),
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """Get crypto token data from CoinGecko and/or DeFiLlama."""
    source_list = [s.strip() for s in sources.split(",")]
    
    if x_payment_id not in paid_requests:
        payment = generate_payment_request(source_list, token)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "payment": payment
            }
        )
    
    results = {}
    
    if "coingecko" in source_list:
        results["coingecko"] = await CoinGeckoAPI.get_token_data(token.lower())
    if "defillama" in source_list:
        results["defillama"] = await DeFiLlamaAPI.get_protocol_tvl(token.lower())
    
    return {"status": "success", "data": results}


@app.get("/api/v2/sec")
async def sec_filings(
    ticker: str = Query(...),
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """Get SEC filings for a company."""
    if x_payment_id not in paid_requests:
        payment = generate_payment_request(["sec_edgar"], ticker)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "payment": payment
            }
        )
    
    data = await SECEdgarAPI.get_company_filings(ticker)
    return {"status": "success", "data": data}


@app.get("/api/v2/stocks")
async def stock_data(
    symbol: str = Query(...),
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """Get stock market data from Alpha Vantage."""
    if x_payment_id not in paid_requests:
        payment = generate_payment_request(["alpha_vantage"], symbol)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required", 
                "payment": payment
            }
        )
    
    quote = await AlphaVantageAPI.get_stock_quote(symbol)
    overview = await AlphaVantageAPI.get_company_overview(symbol)
    
    return {
        "status": "success",
        "data": {
            "quote": quote,
            "overview": overview
        }
    }


@app.get("/api/v2/news")
async def news(
    query: str = Query(...),
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """Get news articles from NewsData.io."""
    if x_payment_id not in paid_requests:
        payment = generate_payment_request(["newsdata"], query)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "payment": payment
            }
        )
    
    data = await NewsDataAPI.get_news(query)
    return {"status": "success", "data": data}


# ============================================
# PAYMENT SIMULATION (Demo)
# ============================================

@app.post("/api/v2/pay")
async def simulate_payment(request: Request):
    """
    Simulate x402 payment completion.
    In production, OWS handles this automatically.
    """
    body = await request.json()
    payment_id = body.get("payment_id")
    
    if payment_id:
        paid_requests.add(payment_id)
        return {
            "status": "paid",
            "payment_id": payment_id,
            "message": "Payment confirmed via x402"
        }
    
    return JSONResponse(
        status_code=400,
        content={"error": "Missing payment_id"}
    )


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "fetchr-api-v2",
        "sources_available": len(DATA_SOURCES)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8402)
