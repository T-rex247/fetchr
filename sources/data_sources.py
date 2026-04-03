"""
Unified Data Source Manager — Allium Edition
Onchain intelligence with x402 micropayments
OWS Hackathon Track #05: The Observatory
"""

import sys
import os
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api_clients.allium import AlliumClient, get_client, COMMON_TOKENS
from gateway.x402_gateway import X402Gateway, get_gateway, SpendingPolicy


class Category(Enum):
    WALLET_INTELLIGENCE = "wallet_intelligence"
    TOKEN_PRICES = "token_prices"
    DEFI_ANALYTICS = "defi_analytics"
    RISK_SCREENING = "risk_screening"
    COMPLIANCE = "compliance"


# Human-friendly category names
CATEGORY_NAMES = {
    Category.WALLET_INTELLIGENCE: "👛 Wallet Intelligence",
    Category.TOKEN_PRICES: "📈 Token Prices",
    Category.DEFI_ANALYTICS: "🏦 DeFi Analytics",
    Category.RISK_SCREENING: "🔍 Risk Screening",
    Category.COMPLIANCE: "📋 Compliance",
}


@dataclass
class DataSource:
    """Represents a data source with pricing."""
    id: str
    name: str
    category: Category
    cost: float
    description: str
    enabled: bool = True
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category.value,
            "cost": self.cost,
            "description": self.description,
            "enabled": self.enabled,
        }


# Define all available data sources - Allium powered
DATA_SOURCES = {
    # Wallet Intelligence
    "wallet_balances": DataSource(
        id="wallet_balances",
        name="Wallet Balances",
        category=Category.WALLET_INTELLIGENCE,
        cost=0.05,
        description="Current token balances for any wallet address",
    ),
    "wallet_transactions": DataSource(
        id="wallet_transactions",
        name="Transaction History",
        category=Category.WALLET_INTELLIGENCE,
        cost=0.08,
        description="Recent transactions with decoded activities",
    ),
    "wallet_pnl": DataSource(
        id="wallet_pnl",
        name="Wallet PnL",
        category=Category.WALLET_INTELLIGENCE,
        cost=0.10,
        description="Profit/loss analysis for a wallet",
    ),
    
    # Token Prices
    "token_price": DataSource(
        id="token_price",
        name="Token Price",
        category=Category.TOKEN_PRICES,
        cost=0.03,
        description="Current price for any token",
    ),
    "price_history": DataSource(
        id="price_history",
        name="Price History",
        category=Category.TOKEN_PRICES,
        cost=0.06,
        description="Historical OHLCV price data",
    ),
    "token_search": DataSource(
        id="token_search",
        name="Token Search",
        category=Category.TOKEN_PRICES,
        cost=0.02,
        description="Search tokens by name or symbol",
    ),
    
    # DeFi Analytics
    "holdings_analysis": DataSource(
        id="holdings_analysis",
        name="Holdings Analysis",
        category=Category.DEFI_ANALYTICS,
        cost=0.08,
        description="Portfolio breakdown with PnL",
    ),
    
    # Risk Screening
    "wallet_screen": DataSource(
        id="wallet_screen",
        name="Wallet Risk Screen",
        category=Category.RISK_SCREENING,
        cost=0.15,
        description="Comprehensive wallet risk assessment",
    ),
    
    # Compliance
    "tx_export": DataSource(
        id="tx_export",
        name="Transaction Export",
        category=Category.COMPLIANCE,
        cost=0.12,
        description="Compliance-ready transaction export",
    ),
}


class DataSourceManager:
    """
    Manages Allium data sources with policy-aware payment integration.
    Agent Treasury Wallet implementation for Challenge #05.
    """
    
    def __init__(self, gateway: Optional[X402Gateway] = None):
        self.gateway = gateway or get_gateway()
        self.allium = get_client()
    
    def list_sources(self, category: Optional[Category] = None) -> List[DataSource]:
        """List available data sources."""
        sources = list(DATA_SOURCES.values())
        if category:
            sources = [s for s in sources if s.category == category]
        return sources
    
    def get_source(self, source_id: str) -> Optional[DataSource]:
        """Get a specific data source."""
        return DATA_SOURCES.get(source_id)
    
    def estimate_cost(self, source_ids: List[str]) -> float:
        """Estimate total cost for a set of sources."""
        total = 0.0
        for sid in source_ids:
            source = DATA_SOURCES.get(sid)
            if source:
                total += source.cost
        return round(total, 2)
    
    def query_source(self, source_id: str, query: str, **kwargs) -> Dict[str, Any]:
        """
        Query a data source with policy-aware payment.
        Returns data, payment status, and policy decision.
        """
        source = DATA_SOURCES.get(source_id)
        if not source:
            return {"success": False, "error": f"Unknown source: {source_id}"}
        
        # Process payment through policy engine
        success, message = self.gateway.pay_for_source(
            source=source.name, 
            amount=source.cost,
            category=source.category.value
        )
        
        if not success:
            return {
                "success": False, 
                "error": message,
                "source": source.name,
                "category": source.category.value,
                "cost": source.cost,
                "policy_message": message,
            }
        
        # Execute query based on source
        try:
            result = self._execute_query(source_id, query, **kwargs)
            return {
                "success": True,
                "source": source.name,
                "category": source.category.value,
                "cost": source.cost,
                "policy_message": message,
                "data": result.data if hasattr(result, 'data') else result,
                "powered_by": "Allium",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "source": source.name,
                "category": source.category.value,
                "cost": source.cost,
                "policy_message": message,
            }
    
    def _execute_query(self, source_id: str, query: str, **kwargs):
        """Execute query on Allium."""
        
        chain = kwargs.get("chain", "ethereum")
        
        if source_id == "wallet_balances":
            # Query is the wallet address
            address = query.strip()
            return self.allium.get_wallet_balances(address, chain)
        
        elif source_id == "wallet_transactions":
            address = query.strip()
            limit = kwargs.get("limit", 50)
            return self.allium.get_wallet_transactions(address, chain, limit)
        
        elif source_id == "wallet_pnl":
            address = query.strip()
            return self.allium.get_wallet_pnl(address, chain)
        
        elif source_id == "token_price":
            # Query can be token address or common name
            if query.upper() in COMMON_TOKENS:
                token = COMMON_TOKENS[query.upper()]
                return self.allium.get_token_price(token["address"], token["chain"])
            else:
                # Assume it's an address
                return self.allium.get_token_price(query.strip(), chain)
        
        elif source_id == "price_history":
            import time
            end_ts = int(time.time())
            start_ts = end_ts - (7 * 24 * 60 * 60)  # 7 days
            
            if query.upper() in COMMON_TOKENS:
                token = COMMON_TOKENS[query.upper()]
                return self.allium.get_price_history(
                    token["address"], token["chain"], start_ts, end_ts
                )
            else:
                return self.allium.get_price_history(query.strip(), chain, start_ts, end_ts)
        
        elif source_id == "token_search":
            return self.allium.search_tokens(query)
        
        elif source_id == "holdings_analysis":
            address = query.strip()
            return self.allium.get_holdings(address, chain)
        
        elif source_id == "wallet_screen":
            # Comprehensive screen: balances + transactions + PnL
            address = query.strip()
            balances = self.allium.get_wallet_balances(address, chain)
            txs = self.allium.get_wallet_transactions(address, chain, 20)
            pnl = self.allium.get_wallet_pnl(address, chain)
            
            return {
                "success": True,
                "data": {
                    "address": address,
                    "chain": chain,
                    "balances": balances.data if balances.success else None,
                    "recent_transactions": txs.data if txs.success else None,
                    "pnl": pnl.data if pnl.success else None,
                }
            }
        
        elif source_id == "tx_export":
            address = query.strip()
            limit = kwargs.get("limit", 100)
            return self.allium.get_wallet_transactions(address, chain, limit)
        
        else:
            raise ValueError(f"Unknown source: {source_id}")
    
    def multi_query(self, source_ids: List[str], query: str, **kwargs) -> Dict[str, Any]:
        """
        Query multiple sources with the same query.
        Returns aggregated results with policy decisions.
        """
        results = {}
        total_cost = 0.0
        approved_count = 0
        denied_count = 0
        
        for source_id in source_ids:
            result = self.query_source(source_id, query, **kwargs)
            results[source_id] = result
            if result.get("success"):
                total_cost += result.get("cost", 0)
                approved_count += 1
            else:
                denied_count += 1
        
        return {
            "query": query,
            "sources_queried": source_ids,
            "total_cost": round(total_cost, 2),
            "approved_count": approved_count,
            "denied_count": denied_count,
            "results": results,
            "powered_by": "Allium",
        }
    
    def get_spending_report(self) -> str:
        """Get spending report from gateway."""
        return self.gateway.get_spending_report()
    
    def get_policy_summary(self) -> str:
        """Get policy summary from gateway."""
        return self.gateway.get_policy_summary()
    
    def get_audit_log(self) -> List[dict]:
        """Get full audit log."""
        return self.gateway.get_audit_log()
    
    def set_budget(self, amount: float):
        """Set spending budget."""
        self.gateway.set_budget(amount)
    
    def set_category_limit(self, category: str, limit: float):
        """Set per-category spending limit."""
        self.gateway.set_category_limit(category, limit)
    
    def set_policy(self, policy: SpendingPolicy):
        """Set full spending policy."""
        self.gateway.set_policy(policy)
    
    def update_policy(self, **kwargs):
        """Update specific policy fields."""
        self.gateway.update_policy(**kwargs)
    
    def get_pending_approvals(self) -> Dict[str, Any]:
        """Get pending approval requests."""
        return self.gateway.spending_log.pending_approvals
    
    def approve_payment(self, payment_id: str, approve: bool = True) -> tuple[bool, str]:
        """Approve or reject a pending payment."""
        return self.gateway.approve_pending(payment_id, approve)


# Singleton
_manager = None

def get_manager() -> DataSourceManager:
    global _manager
    if _manager is None:
        _manager = DataSourceManager()
    return _manager


if __name__ == "__main__":
    from gateway.x402_gateway import SpendingPolicy
    
    manager = DataSourceManager()
    
    # Set up policy for demo
    manager.set_policy(SpendingPolicy(
        session_budget=5.0,
        max_per_query=0.50,
        auto_approve_threshold=0.08,
        max_per_minute=2.0,
        category_limits={
            "wallet_intelligence": 1.5,
            "token_prices": 1.0,
            "risk_screening": 2.0,
        },
    ))
    
    print(manager.get_policy_summary())
    print("\n" + "="*50)
    print("Available sources (Powered by Allium):")
    for source in manager.list_sources():
        cat_name = CATEGORY_NAMES.get(source.category, source.category.value)
        print(f"  - {source.name} ({cat_name}): ${source.cost}")
    
    print("\n" + "="*50)
    print("Testing queries with policy engine...\n")
    
    # Test various queries
    tests = [
        ("token_price", "ETH"),           # Should auto-approve ($0.03 < $0.08)
        ("token_search", "bitcoin"),      # Should auto-approve ($0.02 < $0.08)
        ("wallet_balances", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"),  # Should auto-approve ($0.05 < $0.08)
        ("wallet_pnl", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"),       # Should require approval ($0.10 > $0.08)
    ]
    
    for source_id, query in tests:
        result = manager.query_source(source_id, query)
        status = "✅" if result.get("success") else "❌"
        print(f"{status} {source_id}: {result.get('policy_message', result.get('error'))}")
    
    print("\n" + manager.get_spending_report())
    print("\nPowered by Allium.")
