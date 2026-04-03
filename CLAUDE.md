# fetchr — Agent Treasury Wallet

**Track:** 02 — Agent Spend Governance  
**Tagline:** x402 enables the payment. We control the spending.

## What This Is
Policy engine for AI agent spending. Session budgets, per-query caps, category limits, velocity controls, approval workflows, audit logs.

## Stack
- Python 3.11+
- FastAPI (gateway)
- Streamlit (UI)
- SQLite (audit log)
- x402 protocol

## Run
```bash
python3 -m streamlit run ui/app.py --server.port 8501
```

## Key Files
- `gateway/x402_gateway.py` — Policy engine + payment gateway
- `sources/data_sources.py` — Data source definitions
- `ui/app.py` — Streamlit dashboard
- `DEMO_SCRIPT.md` — Pitch script for judges

## Architecture
```
Policy Engine (approve/deny/require-approval)
     ↓
x402 Payment Gateway
     ↓
Data Sources (Polymarket, CoinGecko, EDGAR, etc.)
```

## Wallet
- Chain: Base
- Token: USDC
- Address: 0xDf63BAee21259c7B69ddEf922B6e5254105991a3
