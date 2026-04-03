"""
Mock x402-enabled data APIs for fetchr demo.
These endpoints return HTTP 402 Payment Required until paid.
"""

from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import JSONResponse
import json
from datetime import datetime
import hashlib

app = FastAPI(title="fetchr Data APIs", version="0.1.0")

# In-memory payment tracking (demo only)
paid_requests = set()

def generate_payment_id(endpoint: str, query: str) -> str:
    """Generate unique payment ID for a request."""
    return hashlib.sha256(f"{endpoint}:{query}:{datetime.now().isoformat()}".encode()).hexdigest()[:16]


# ============================================
# PREDICTION MARKETS DATA API
# ============================================

PREDICTION_DATA = {
    "2026_midterms": {
        "source": "Aggregated Prediction Markets",
        "last_updated": "2026-04-01T23:00:00Z",
        "markets": [
            {
                "platform": "Polymarket",
                "question": "Will Republicans control the Senate after 2026 midterms?",
                "yes_price": 0.62,
                "volume_24h": 1250000,
                "total_volume": 45000000
            },
            {
                "platform": "Polymarket", 
                "question": "Will Democrats gain House seats in 2026?",
                "yes_price": 0.41,
                "volume_24h": 890000,
                "total_volume": 28000000
            },
            {
                "platform": "Kalshi",
                "question": "Republican Senate majority after 2026 election",
                "yes_price": 0.59,
                "volume_24h": 320000,
                "total_volume": 12000000
            }
        ],
        "sentiment_summary": "Markets lean Republican for Senate control (60% avg), uncertain on House gains for Democrats (41%)"
    },
    "fed_rate_cuts": {
        "source": "Aggregated Prediction Markets",
        "last_updated": "2026-04-01T22:00:00Z",
        "markets": [
            {
                "platform": "Kalshi",
                "question": "Fed funds rate below 4% by end of 2026",
                "yes_price": 0.73,
                "volume_24h": 450000,
                "total_volume": 18000000
            },
            {
                "platform": "Polymarket",
                "question": "At least 3 Fed rate cuts in 2026",
                "yes_price": 0.68,
                "volume_24h": 620000,
                "total_volume": 22000000
            }
        ],
        "sentiment_summary": "Strong consensus (70%+) expecting multiple rate cuts in 2026"
    }
}

@app.get("/api/v1/prediction-markets")
async def prediction_markets(
    query: str = "2026_midterms",
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """
    Premium prediction markets data.
    Cost: $0.25 per query
    """
    payment_key = f"prediction:{query}:{x_payment_id}"
    
    # Check if paid
    if x_payment_id not in paid_requests:
        payment_id = generate_payment_id("prediction", query)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "message": "This endpoint requires x402 payment",
                "payment": {
                    "id": payment_id,
                    "amount": "0.25",
                    "currency": "USDC",
                    "chain": "solana",
                    "recipient": "fetchr-treasury.sol",
                    "memo": f"prediction-markets:{query}",
                    "expires_at": "2026-04-02T01:00:00Z"
                },
                "x402": {
                    "version": "1.0",
                    "accepts": ["solana/usdc", "base/usdc"]
                }
            },
            headers={
                "X-Payment-Required": "true",
                "X-Payment-Amount": "0.25",
                "X-Payment-Currency": "USDC"
            }
        )
    
    # Return data if paid
    data = PREDICTION_DATA.get(query, PREDICTION_DATA["2026_midterms"])
    return {
        "status": "success",
        "cost": "$0.25",
        "data": data
    }


# ============================================
# CRYPTO / ON-CHAIN DATA API  
# ============================================

CRYPTO_DATA = {
    "griffain": {
        "token": "GRIFFAIN",
        "chain": "solana",
        "last_updated": "2026-04-01T23:30:00Z",
        "price_usd": 0.0842,
        "market_cap": 84200000,
        "volume_24h": 12500000,
        "holders": 45230,
        "whale_wallets": [
            {
                "address": "7xKX...9mPq",
                "balance": 125000000,
                "pct_supply": 2.5,
                "last_tx": "2026-04-01T18:00:00Z",
                "action": "accumulating"
            },
            {
                "address": "3nYz...kL2w", 
                "balance": 98000000,
                "pct_supply": 1.96,
                "last_tx": "2026-04-01T20:00:00Z",
                "action": "holding"
            },
            {
                "address": "9pQr...vX4m",
                "balance": 75000000,
                "pct_supply": 1.5,
                "last_tx": "2026-03-28T12:00:00Z",
                "action": "distributed 10M to new wallet"
            }
        ],
        "defi_tvl": 8500000,
        "social_sentiment": {
            "twitter_mentions_24h": 2840,
            "sentiment_score": 0.72,
            "trending_rank": 15
        }
    }
}

@app.get("/api/v1/crypto-data")
async def crypto_data(
    token: str = "griffain",
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """
    Premium on-chain and whale tracking data.
    Cost: $0.40 per query
    """
    if x_payment_id not in paid_requests:
        payment_id = generate_payment_id("crypto", token)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "message": "This endpoint requires x402 payment",
                "payment": {
                    "id": payment_id,
                    "amount": "0.40",
                    "currency": "USDC",
                    "chain": "solana",
                    "recipient": "fetchr-treasury.sol",
                    "memo": f"crypto-data:{token}"
                },
                "x402": {
                    "version": "1.0",
                    "accepts": ["solana/usdc", "base/usdc"]
                }
            },
            headers={
                "X-Payment-Required": "true",
                "X-Payment-Amount": "0.40",
                "X-Payment-Currency": "USDC"
            }
        )
    
    data = CRYPTO_DATA.get(token.lower(), CRYPTO_DATA["griffain"])
    return {
        "status": "success", 
        "cost": "$0.40",
        "data": data
    }


# ============================================
# SEC FILINGS DATA API
# ============================================

SEC_DATA = {
    "nvidia_10k_ai_chips": {
        "company": "NVIDIA Corporation",
        "ticker": "NVDA",
        "filings_analyzed": ["10-K 2024", "10-K 2025", "10-K 2026"],
        "topic": "AI chip supply constraints",
        "extracted_insights": [
            {
                "filing": "10-K 2024",
                "date": "2024-02-21",
                "excerpt": "Demand for our Data Center products, different different different, including different different AI, different cloud, different computing different...",
                "key_point": "Acknowledged significant demand exceeding supply for H100 GPUs"
            },
            {
                "filing": "10-K 2025",
                "date": "2025-02-20",
                "excerpt": "We have expanded our manufacturing partnerships and increased wafer commitments...",
                "key_point": "Expanded TSMC partnership, 40% increase in wafer allocation"
            },
            {
                "filing": "10-K 2026",
                "date": "2026-02-19",
                "excerpt": "Supply constraints have materially eased for our Blackwell architecture...",
                "key_point": "Supply/demand approaching balance, lead times reduced from 52 to 16 weeks"
            }
        ],
        "summary": "NVIDIA's AI chip supply evolved from severe constraints (2024) to expanded manufacturing (2025) to near-balance (2026). Lead times dropped from 52 weeks to 16 weeks."
    }
}

@app.get("/api/v1/sec-filings")
async def sec_filings(
    query: str = "nvidia_10k_ai_chips",
    x_payment_id: str = Header(None, alias="X-Payment-ID")
):
    """
    Premium parsed SEC filing data with AI-extracted insights.
    Cost: $0.50 per query
    """
    if x_payment_id not in paid_requests:
        payment_id = generate_payment_id("sec", query)
        return JSONResponse(
            status_code=402,
            content={
                "error": "Payment Required",
                "message": "This endpoint requires x402 payment",
                "payment": {
                    "id": payment_id,
                    "amount": "0.50",
                    "currency": "USDC",
                    "chain": "solana",
                    "recipient": "fetchr-treasury.sol",
                    "memo": f"sec-filings:{query}"
                },
                "x402": {
                    "version": "1.0",
                    "accepts": ["solana/usdc", "base/usdc"]
                }
            },
            headers={
                "X-Payment-Required": "true",
                "X-Payment-Amount": "0.50",
                "X-Payment-Currency": "USDC"
            }
        )
    
    data = SEC_DATA.get(query, SEC_DATA["nvidia_10k_ai_chips"])
    return {
        "status": "success",
        "cost": "$0.50",
        "data": data
    }


# ============================================
# PAYMENT SIMULATION (for demo)
# ============================================

@app.post("/api/v1/simulate-payment")
async def simulate_payment(request: Request):
    """
    Simulates x402 payment completion.
    In production, OWS handles this automatically.
    """
    body = await request.json()
    payment_id = body.get("payment_id")
    
    if payment_id:
        paid_requests.add(payment_id)
        return {"status": "paid", "payment_id": payment_id}
    
    return {"status": "error", "message": "Missing payment_id"}


@app.get("/health")
async def health():
    return {"status": "ok", "service": "fetchr-data-apis"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8402)
