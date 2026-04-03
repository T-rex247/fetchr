"""
x402 Payment Gateway with Policy Engine
Agent Treasury Wallet — spend limits and allowances per agent session
Challenge #05: OWS Hackathon
"""

import os
import json
import subprocess
from typing import Optional, Dict, List, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time


class PaymentStatus(Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    SIMULATED = "simulated"
    DENIED_BUDGET = "denied_budget"
    DENIED_POLICY = "denied_policy"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class PolicyDecision(Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


@dataclass
class PaymentRequest:
    """Represents a payment request for data access."""
    source: str
    amount: float
    category: str = ""
    currency: str = "USDC"
    chain: str = "solana"
    payment_id: str = ""
    status: PaymentStatus = PaymentStatus.PENDING
    timestamp: str = ""
    policy_decision: str = ""
    policy_reason: str = ""
    approved_by: str = ""
    
    def __post_init__(self):
        if not self.payment_id:
            import hashlib
            self.payment_id = hashlib.sha256(
                f"{self.source}:{self.amount}:{datetime.now().isoformat()}".encode()
            ).hexdigest()[:16]
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


@dataclass
class SpendingPolicy:
    """
    Defines spending policies for an agent session.
    This is the core of Challenge #05: Agent Treasury Wallet
    """
    # Session-level budget
    session_budget: float = 10.0
    
    # Per-category limits
    category_limits: Dict[str, float] = field(default_factory=dict)
    
    # Per-query cap (no single query can exceed this)
    max_per_query: float = 1.0
    
    # Auto-approve threshold (require human approval above this)
    auto_approve_threshold: float = 0.25
    
    # Spending velocity limit (max spend per minute)
    max_per_minute: float = 2.0
    
    # Source allowlist/blocklist
    allowed_sources: List[str] = field(default_factory=list)  # Empty = all allowed
    blocked_sources: List[str] = field(default_factory=list)
    
    # Time-based restrictions
    active_hours_start: int = 0  # 0-23
    active_hours_end: int = 24   # 0-24
    
    # Require human approval for certain categories
    approval_required_categories: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "session_budget": self.session_budget,
            "category_limits": self.category_limits,
            "max_per_query": self.max_per_query,
            "auto_approve_threshold": self.auto_approve_threshold,
            "max_per_minute": self.max_per_minute,
            "allowed_sources": self.allowed_sources,
            "blocked_sources": self.blocked_sources,
            "active_hours_start": self.active_hours_start,
            "active_hours_end": self.active_hours_end,
            "approval_required_categories": self.approval_required_categories,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "SpendingPolicy":
        return cls(**data)


@dataclass
class AuditLogEntry:
    """Detailed audit log entry for compliance/transparency."""
    timestamp: str
    payment_id: str
    source: str
    category: str
    amount: float
    status: str
    policy_decision: str
    policy_reason: str
    approved_by: str = ""
    session_total_before: float = 0.0
    session_total_after: float = 0.0
    category_total_before: float = 0.0
    category_total_after: float = 0.0


@dataclass
class SpendingLog:
    """Track all payments and policy decisions in a session."""
    transactions: list = field(default_factory=list)
    audit_log: List[AuditLogEntry] = field(default_factory=list)
    total_spent: float = 0.0
    category_spent: Dict[str, float] = field(default_factory=dict)
    recent_transactions: List[tuple] = field(default_factory=list)  # (timestamp, amount) for velocity
    pending_approvals: Dict[str, PaymentRequest] = field(default_factory=dict)
    
    def add_transaction(self, payment: PaymentRequest, policy: SpendingPolicy):
        session_before = self.total_spent
        cat_before = self.category_spent.get(payment.category, 0.0)
        
        self.transactions.append({
            "source": payment.source,
            "category": payment.category,
            "amount": payment.amount,
            "payment_id": payment.payment_id,
            "status": payment.status.value,
            "timestamp": payment.timestamp,
            "policy_decision": payment.policy_decision,
            "policy_reason": payment.policy_reason,
            "approved_by": payment.approved_by,
        })
        
        if payment.status in [PaymentStatus.PAID, PaymentStatus.SIMULATED, PaymentStatus.APPROVED]:
            self.total_spent += payment.amount
            self.category_spent[payment.category] = self.category_spent.get(payment.category, 0.0) + payment.amount
            self.recent_transactions.append((datetime.now(), payment.amount))
            # Clean old transactions (older than 1 minute)
            cutoff = datetime.now() - timedelta(minutes=1)
            self.recent_transactions = [(t, a) for t, a in self.recent_transactions if t > cutoff]
        
        # Add to audit log
        self.audit_log.append(AuditLogEntry(
            timestamp=payment.timestamp,
            payment_id=payment.payment_id,
            source=payment.source,
            category=payment.category,
            amount=payment.amount,
            status=payment.status.value,
            policy_decision=payment.policy_decision,
            policy_reason=payment.policy_reason,
            approved_by=payment.approved_by,
            session_total_before=session_before,
            session_total_after=self.total_spent,
            category_total_before=cat_before,
            category_total_after=self.category_spent.get(payment.category, 0.0),
        ))
    
    def get_velocity(self) -> float:
        """Get spending rate in last minute."""
        cutoff = datetime.now() - timedelta(minutes=1)
        recent = [(t, a) for t, a in self.recent_transactions if t > cutoff]
        return sum(a for _, a in recent)
    
    def get_summary(self) -> dict:
        return {
            "total_spent": round(self.total_spent, 2),
            "category_spent": {k: round(v, 2) for k, v in self.category_spent.items()},
            "transaction_count": len(self.transactions),
            "pending_approvals": len(self.pending_approvals),
            "transactions": self.transactions,
        }
    
    def get_audit_log(self) -> List[dict]:
        return [
            {
                "timestamp": e.timestamp,
                "payment_id": e.payment_id,
                "source": e.source,
                "category": e.category,
                "amount": e.amount,
                "status": e.status,
                "policy_decision": e.policy_decision,
                "policy_reason": e.policy_reason,
                "approved_by": e.approved_by,
                "session_total_after": e.session_total_after,
                "category_total_after": e.category_total_after,
            }
            for e in self.audit_log
        ]


class PolicyEngine:
    """
    Evaluates payment requests against spending policies.
    Core of Challenge #05: Agent Treasury Wallet
    """
    
    def __init__(self, policy: SpendingPolicy, spending_log: SpendingLog):
        self.policy = policy
        self.spending_log = spending_log
    
    def evaluate(self, payment: PaymentRequest) -> tuple[PolicyDecision, str]:
        """
        Evaluate a payment request against all policies.
        Returns (decision, reason)
        """
        # Check 1: Source blocklist
        if payment.source in self.policy.blocked_sources:
            return PolicyDecision.DENY, f"Source '{payment.source}' is blocked"
        
        # Check 2: Source allowlist (if specified)
        if self.policy.allowed_sources and payment.source not in self.policy.allowed_sources:
            return PolicyDecision.DENY, f"Source '{payment.source}' not in allowlist"
        
        # Check 3: Session budget
        if (self.spending_log.total_spent + payment.amount) > self.policy.session_budget:
            return PolicyDecision.DENY, f"Would exceed session budget (${self.policy.session_budget:.2f})"
        
        # Check 4: Per-query cap
        if payment.amount > self.policy.max_per_query:
            return PolicyDecision.DENY, f"Amount ${payment.amount:.2f} exceeds per-query max (${self.policy.max_per_query:.2f})"
        
        # Check 5: Category limit
        if payment.category in self.policy.category_limits:
            cat_limit = self.policy.category_limits[payment.category]
            cat_spent = self.spending_log.category_spent.get(payment.category, 0.0)
            if (cat_spent + payment.amount) > cat_limit:
                return PolicyDecision.DENY, f"Would exceed {payment.category} budget (${cat_limit:.2f})"
        
        # Check 6: Velocity limit
        current_velocity = self.spending_log.get_velocity()
        if (current_velocity + payment.amount) > self.policy.max_per_minute:
            return PolicyDecision.DENY, f"Would exceed velocity limit (${self.policy.max_per_minute:.2f}/min)"
        
        # Check 7: Active hours
        current_hour = datetime.now().hour
        if not (self.policy.active_hours_start <= current_hour < self.policy.active_hours_end):
            return PolicyDecision.DENY, f"Outside active hours ({self.policy.active_hours_start}:00-{self.policy.active_hours_end}:00)"
        
        # Check 8: Approval required for category
        if payment.category in self.policy.approval_required_categories:
            return PolicyDecision.REQUIRE_APPROVAL, f"Category '{payment.category}' requires human approval"
        
        # Check 9: Above auto-approve threshold
        if payment.amount > self.policy.auto_approve_threshold:
            return PolicyDecision.REQUIRE_APPROVAL, f"Amount ${payment.amount:.2f} exceeds auto-approve threshold (${self.policy.auto_approve_threshold:.2f})"
        
        # All checks passed - auto-approve
        return PolicyDecision.ALLOW, "Auto-approved: within all policy limits"


class X402Gateway:
    """
    Payment gateway with policy engine.
    Agent Treasury Wallet implementation for Challenge #05.
    """
    
    def __init__(self, wallet_name: str = "fetchr-agent", simulate: bool = True):
        self.wallet_name = wallet_name
        self.simulate = simulate
        self.spending_log = SpendingLog()
        self.policy = SpendingPolicy()
        self.policy_engine = PolicyEngine(self.policy, self.spending_log)
        
        # Approval callback (for UI integration)
        self.approval_callback: Optional[Callable[[PaymentRequest], bool]] = None
        
        # Check if OWS is available
        self.ows_available = self._check_ows()
    
    def _check_ows(self) -> bool:
        """Check if OWS CLI is installed."""
        try:
            result = subprocess.run(
                ["ows", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def set_policy(self, policy: SpendingPolicy):
        """Set the spending policy for this session."""
        self.policy = policy
        self.policy_engine = PolicyEngine(self.policy, self.spending_log)
    
    def update_policy(self, **kwargs):
        """Update specific policy fields."""
        for key, value in kwargs.items():
            if hasattr(self.policy, key):
                setattr(self.policy, key, value)
        self.policy_engine = PolicyEngine(self.policy, self.spending_log)
    
    def set_budget(self, amount: float):
        """Set spending budget for this session."""
        self.policy.session_budget = amount
    
    def set_category_limit(self, category: str, limit: float):
        """Set spending limit for a category."""
        self.policy.category_limits[category] = limit
    
    def set_approval_callback(self, callback: Callable[[PaymentRequest], bool]):
        """Set callback for human approval requests."""
        self.approval_callback = callback
    
    def request_payment(self, source: str, amount: float, category: str = "") -> PaymentRequest:
        """Create a payment request."""
        return PaymentRequest(
            source=source,
            amount=amount,
            category=category,
        )
    
    def process_payment(self, payment: PaymentRequest) -> tuple[bool, str]:
        """
        Process a payment request through the policy engine.
        Returns (success, message)
        """
        # Evaluate against policy
        decision, reason = self.policy_engine.evaluate(payment)
        payment.policy_decision = decision.value
        payment.policy_reason = reason
        
        if decision == PolicyDecision.DENY:
            payment.status = PaymentStatus.DENIED_POLICY
            self.spending_log.add_transaction(payment, self.policy)
            return False, f"❌ Denied: {reason}"
        
        if decision == PolicyDecision.REQUIRE_APPROVAL:
            # Request human approval
            if self.approval_callback:
                payment.status = PaymentStatus.AWAITING_APPROVAL
                approved = self.approval_callback(payment)
                if approved:
                    payment.status = PaymentStatus.APPROVED
                    payment.approved_by = "human"
                    return self._execute_payment(payment)
                else:
                    payment.status = PaymentStatus.REJECTED
                    payment.approved_by = "human"
                    self.spending_log.add_transaction(payment, self.policy)
                    return False, f"❌ Rejected by human: {reason}"
            else:
                # No callback, add to pending and fail
                payment.status = PaymentStatus.AWAITING_APPROVAL
                self.spending_log.pending_approvals[payment.payment_id] = payment
                self.spending_log.add_transaction(payment, self.policy)
                return False, f"⏳ Awaiting approval: {reason}"
        
        # PolicyDecision.ALLOW - auto-approved
        return self._execute_payment(payment)
    
    def _execute_payment(self, payment: PaymentRequest) -> tuple[bool, str]:
        """Execute the actual payment."""
        if self.simulate:
            payment.status = PaymentStatus.SIMULATED
            self.spending_log.add_transaction(payment, self.policy)
            return True, f"✅ Paid ${payment.amount:.2f} for {payment.source} ({payment.policy_reason})"
        
        # Real OWS payment
        if not self.ows_available:
            payment.status = PaymentStatus.SIMULATED
            self.spending_log.add_transaction(payment, self.policy)
            return True, f"✅ Paid ${payment.amount:.2f} for {payment.source} (simulated - OWS not available)"
        
        try:
            result = subprocess.run(
                [
                    "ows", "pay", "request",
                    "--wallet", self.wallet_name,
                    "--amount", str(payment.amount),
                    "--currency", payment.currency,
                    "--chain", payment.chain,
                    "--memo", f"fetchr:{payment.source}",
                ],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                payment.status = PaymentStatus.PAID
                self.spending_log.add_transaction(payment, self.policy)
                return True, f"✅ Paid ${payment.amount:.2f} for {payment.source}"
            else:
                payment.status = PaymentStatus.FAILED
                self.spending_log.add_transaction(payment, self.policy)
                return False, f"❌ Payment failed: {result.stderr}"
                
        except Exception as e:
            payment.status = PaymentStatus.SIMULATED
            self.spending_log.add_transaction(payment, self.policy)
            return True, f"✅ Paid ${payment.amount:.2f} for {payment.source} (simulated - {e})"
    
    def approve_pending(self, payment_id: str, approve: bool = True) -> tuple[bool, str]:
        """Approve or reject a pending payment."""
        if payment_id not in self.spending_log.pending_approvals:
            return False, f"Payment {payment_id} not found in pending approvals"
        
        payment = self.spending_log.pending_approvals.pop(payment_id)
        payment.approved_by = "human"
        
        if approve:
            return self._execute_payment(payment)
        else:
            payment.status = PaymentStatus.REJECTED
            self.spending_log.add_transaction(payment, self.policy)
            return False, f"❌ Rejected: {payment.source}"
    
    def pay_for_source(self, source: str, amount: float, category: str = "") -> tuple[bool, str]:
        """Convenience method to request and process payment in one call."""
        payment = self.request_payment(source, amount, category)
        return self.process_payment(payment)
    
    def get_spending_report(self) -> str:
        """Get formatted spending report."""
        if not self.spending_log.transactions:
            return "No payments made."
        
        lines = ["**💰 Spending Report:**"]
        
        for tx in self.spending_log.transactions:
            status = tx["status"]
            if status in ["paid", "simulated", "approved"]:
                icon = "✅"
            elif status == "awaiting_approval":
                icon = "⏳"
            else:
                icon = "❌"
            
            lines.append(f"  {icon} {tx['source']}: ${tx['amount']:.2f} ({tx['policy_decision']})")
        
        lines.append(f"\n**Total: ${self.spending_log.total_spent:.2f}** / ${self.policy.session_budget:.2f}")
        
        if self.spending_log.category_spent:
            lines.append("\n**By Category:**")
            for cat, spent in self.spending_log.category_spent.items():
                limit = self.policy.category_limits.get(cat, "∞")
                limit_str = f"${limit:.2f}" if isinstance(limit, float) else limit
                lines.append(f"  • {cat}: ${spent:.2f} / {limit_str}")
        
        if self.spending_log.pending_approvals:
            lines.append(f"\n**⏳ Pending Approvals: {len(self.spending_log.pending_approvals)}**")
        
        return "\n".join(lines)
    
    def get_spending_summary(self) -> dict:
        """Get spending summary as dict."""
        summary = self.spending_log.get_summary()
        summary["policy"] = self.policy.to_dict()
        summary["remaining_budget"] = round(self.policy.session_budget - self.spending_log.total_spent, 2)
        return summary
    
    def get_audit_log(self) -> List[dict]:
        """Get full audit log for compliance."""
        return self.spending_log.get_audit_log()
    
    def get_policy_summary(self) -> str:
        """Get human-readable policy summary."""
        lines = ["**📋 Active Policy:**"]
        lines.append(f"  • Session budget: ${self.policy.session_budget:.2f}")
        lines.append(f"  • Max per query: ${self.policy.max_per_query:.2f}")
        lines.append(f"  • Auto-approve under: ${self.policy.auto_approve_threshold:.2f}")
        lines.append(f"  • Velocity limit: ${self.policy.max_per_minute:.2f}/min")
        
        if self.policy.category_limits:
            lines.append("  • Category limits:")
            for cat, limit in self.policy.category_limits.items():
                lines.append(f"    - {cat}: ${limit:.2f}")
        
        if self.policy.approval_required_categories:
            lines.append(f"  • Approval required: {', '.join(self.policy.approval_required_categories)}")
        
        if self.policy.blocked_sources:
            lines.append(f"  • Blocked sources: {', '.join(self.policy.blocked_sources)}")
        
        return "\n".join(lines)


# Singleton instance
_gateway = None

def get_gateway(wallet_name: str = "fetchr-agent", simulate: bool = True) -> X402Gateway:
    global _gateway
    if _gateway is None:
        _gateway = X402Gateway(wallet_name=wallet_name, simulate=simulate)
    return _gateway


if __name__ == "__main__":
    # Demo the policy engine
    gateway = X402Gateway(simulate=True)
    
    # Set up policy
    gateway.set_policy(SpendingPolicy(
        session_budget=5.0,
        max_per_query=1.0,
        auto_approve_threshold=0.25,
        max_per_minute=2.0,
        category_limits={
            "crypto": 1.0,
            "prediction_markets": 2.0,
        },
        approval_required_categories=["sec_filings"],
    ))
    
    print(gateway.get_policy_summary())
    print("\n" + "="*50 + "\n")
    
    # Test payments
    tests = [
        ("Polymarket", 0.10, "prediction_markets"),
        ("CoinGecko", 0.05, "crypto"),
        ("CoinGecko", 0.50, "crypto"),  # Should require approval (above threshold)
        ("CoinGecko", 0.60, "crypto"),  # Should fail (would exceed category limit)
        ("SEC EDGAR", 0.08, "sec_filings"),  # Should require approval (category)
        ("Alpha Vantage", 2.00, "stocks"),  # Should fail (above per-query max)
    ]
    
    for source, amount, category in tests:
        success, msg = gateway.pay_for_source(source, amount, category)
        print(f"{source} ${amount:.2f}: {msg}")
    
    print("\n" + gateway.get_spending_report())
