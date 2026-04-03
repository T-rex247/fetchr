# 🔐 fetchr — Agent Treasury Wallet

> **OWS Hackathon Challenge #05**: *Spend limits and allowances per agent session*

fetchr is an **Agent Treasury Wallet** that demonstrates policy-controlled spending for AI agents purchasing data through x402 micropayments.

## 🎯 The Problem

AI agents need to purchase data autonomously, but:
- **No controls** → Runaway spending
- **No transparency** → Can't audit what agents bought
- **No policies** → CFOs won't approve agent budgets

## 💡 The Solution

fetchr provides a **Policy Engine** that sits between agents and data sources:

```
Agent → Policy Engine → x402 Payment → Data Source
         ↓
    • Budget checks
    • Category limits  
    • Approval workflows
    • Velocity controls
    • Audit logging
```

## 🔧 Policy Features

| Feature | Description |
|---------|-------------|
| **Session Budget** | Max total spend per session |
| **Per-Query Cap** | No single query exceeds X |
| **Auto-Approve Threshold** | Auto-approve under $0.10, require human approval above |
| **Category Limits** | Max $1 on Crypto, $2 on Prediction Markets, etc. |
| **Velocity Limit** | Max $2/minute (prevent runaway agents) |
| **Blocked Sources** | Deny specific data sources |
| **Time Restrictions** | Only active during business hours |
| **Audit Log** | Every transaction logged with policy decision |

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the demo
./run.sh demo
# Opens http://localhost:8501
```

## 📊 Demo Flow

1. **Set Policies** — Configure budget, limits, approval thresholds
2. **Select Sources** — Choose data sources (Polymarket, CoinGecko, etc.)
3. **Run Query** — Agent attempts to purchase data
4. **Policy Evaluation** — Each request checked against policies:
   - ✅ **Allow** → Auto-approved, payment processed
   - ⏳ **Require Approval** → Human must approve/reject
   - ❌ **Deny** → Blocked by policy
5. **Audit Log** — Full record of all decisions

## 🏗️ Architecture

```
fetchr/
├── gateway/
│   └── x402_gateway.py     # Policy Engine + Payment Gateway
├── sources/
│   └── data_sources.py     # Data source manager
├── api_clients/
│   ├── polymarket.py       # Prediction markets
│   ├── coingecko.py        # Crypto prices
│   ├── defillama.py        # DeFi data
│   ├── alphavantage.py     # Stock market
│   ├── sec_edgar.py        # SEC filings
│   └── newsdata.py         # News
└── ui/
    └── app.py              # Streamlit demo UI
```

## 📋 Policy Engine Code

```python
from gateway.x402_gateway import X402Gateway, SpendingPolicy

# Create gateway with policy
gateway = X402Gateway(simulate=True)
gateway.set_policy(SpendingPolicy(
    session_budget=5.0,           # Max $5 this session
    max_per_query=0.50,           # No single query over $0.50
    auto_approve_threshold=0.10,  # Auto-approve under $0.10
    max_per_minute=2.0,           # Max $2/minute velocity
    category_limits={
        "crypto_defi": 1.0,       # Max $1 on crypto
        "prediction_markets": 2.0, # Max $2 on prediction markets
    },
    approval_required_categories=["sec_filings"],  # Always require approval
))

# Agent attempts to purchase data
success, message = gateway.pay_for_source(
    source="CoinGecko",
    amount=0.05,
    category="crypto_defi"
)
# Returns: (True, "✅ Paid $0.05 for CoinGecko (Auto-approved: within all policy limits)")
```

## 🎰 Data Sources

| Source | Category | Cost | Description |
|--------|----------|------|-------------|
| Polymarket | Prediction Markets | $0.10 | Market odds & volumes |
| CoinGecko | Crypto/DeFi | $0.05 | Crypto prices & trends |
| DeFiLlama | Crypto/DeFi | $0.03 | DeFi TVL & yields |
| Alpha Vantage | Stock Market | $0.10 | Stock quotes & fundamentals |
| SEC EDGAR | SEC Filings | $0.08 | Company filings & disclosures |
| NewsData | News | $0.10 | News articles |

## 🔐 Why This Matters

**For Enterprises:**
- No CFO will let agents spend freely
- Need audit trails for compliance
- Category budgets prevent overspend

**For the Agent Economy:**
- Agents need to purchase data autonomously
- x402 enables micropayments
- Policy engine adds the missing control layer

## 🏆 Challenge #05 Alignment

> *"Agent treasury wallet: spend limits and allowances per agent session"*

fetchr directly implements this challenge:
- ✅ Session-scoped budgets
- ✅ Per-query limits
- ✅ Category allowances
- ✅ Approval workflows
- ✅ Velocity controls
- ✅ Full audit log

## 💰 Live Wallet

This demo uses a **real funded wallet** on mainnet:

| Chain | Asset | Balance | Address |
|-------|-------|---------|--------|
| Base | USDC | $2.05 | `0xDf63BAee21259c7B69ddEf922B6e5254105991a3` |
| Base | ETH | ~$8 | `0xDf63BAee21259c7B69ddEf922B6e5254105991a3` |
| Solana | USDC | $5.09 | `BfL17YafZ7qeYi6ZK15RgDhQR6tKTqhB4n4zVsj7uuFt` |
| Solana | SOL | 0.25 | `BfL17YafZ7qeYi6ZK15RgDhQR6tKTqhB4n4zVsj7uuFt` |

## 📜 License

MIT — Built for the OWS Hackathon, April 2026
