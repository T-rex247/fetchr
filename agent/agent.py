"""
fetchr Agent — AI research agent that pays for data via x402
"""

import os
import json
import httpx
import subprocess
from anthropic import Anthropic
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime

# Config
API_BASE = os.getenv("FETCHR_API_BASE", "http://localhost:8402")
WALLET_NAME = os.getenv("FETCHR_WALLET", "fetchr-agent")
MAX_SPEND_PER_QUERY = float(os.getenv("FETCHR_MAX_SPEND", "5.00"))

@dataclass
class SpendingLog:
    """Track all payments made during a session."""
    transactions: list = field(default_factory=list)
    total_spent: float = 0.0
    
    def add(self, source: str, amount: float, payment_id: str):
        self.transactions.append({
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "amount": amount,
            "payment_id": payment_id
        })
        self.total_spent += amount
    
    def summary(self) -> str:
        if not self.transactions:
            return "No payments made."
        lines = ["**Spending Report:**"]
        for tx in self.transactions:
            lines.append(f"- {tx['source']}: ${tx['amount']:.2f}")
        lines.append(f"\n**Total: ${self.total_spent:.2f}**")
        return "\n".join(lines)


class FetchrAgent:
    def __init__(self):
        self.client = Anthropic()
        self.http = httpx.Client(timeout=30)
        self.spending = SpendingLog()
        self.budget_remaining = MAX_SPEND_PER_QUERY
        
    def pay_with_ows(self, payment_info: dict) -> Optional[str]:
        """
        Execute x402 payment using OWS CLI.
        Returns payment_id if successful.
        """
        amount = float(payment_info.get("amount", 0))
        
        # Check budget
        if amount > self.budget_remaining:
            return None
            
        payment_id = payment_info.get("id")
        
        # In production: ows pay request <url>
        # For demo, we simulate the payment
        try:
            # Simulate OWS payment
            response = self.http.post(
                f"{API_BASE}/api/v1/simulate-payment",
                json={"payment_id": payment_id}
            )
            if response.status_code == 200:
                self.budget_remaining -= amount
                return payment_id
        except Exception as e:
            print(f"Payment error: {e}")
        
        return None
    
    def fetch_data(self, endpoint: str, params: dict = {}) -> dict:
        """
        Fetch data from x402-enabled endpoint.
        Automatically handles payment if required.
        """
        url = f"{API_BASE}{endpoint}"
        
        # First request (will get 402)
        response = self.http.get(url, params=params)
        
        if response.status_code == 402:
            # Payment required
            data = response.json()
            payment_info = data.get("payment", {})
            source_name = endpoint.split("/")[-1]
            amount = float(payment_info.get("amount", 0))
            
            print(f"💰 Payment required: ${amount} for {source_name}")
            
            # Pay with OWS
            payment_id = self.pay_with_ows(payment_info)
            
            if payment_id:
                # Log the spend
                self.spending.add(source_name, amount, payment_id)
                print(f"✅ Paid ${amount} — remaining budget: ${self.budget_remaining:.2f}")
                
                # Retry with payment proof
                response = self.http.get(
                    url, 
                    params=params,
                    headers={"X-Payment-ID": payment_id}
                )
            else:
                return {"error": f"Payment failed or exceeds budget (${self.budget_remaining:.2f} remaining)"}
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"Request failed: {response.status_code}"}

    def get_tools(self):
        """Define tools the agent can use."""
        return [
            {
                "name": "search_prediction_markets",
                "description": "Search prediction market data for political, economic, or event outcomes. Cost: $0.25. Available queries: '2026_midterms', 'fed_rate_cuts'",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The topic to search: '2026_midterms' or 'fed_rate_cuts'"
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "search_crypto_data",
                "description": "Get on-chain metrics, whale wallet movements, and social sentiment for crypto tokens. Cost: $0.40. Example tokens: 'griffain'",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "token": {
                            "type": "string",
                            "description": "Token symbol to analyze (e.g., 'griffain')"
                        }
                    },
                    "required": ["token"]
                }
            },
            {
                "name": "search_sec_filings",
                "description": "Search parsed SEC filings with AI-extracted insights. Cost: $0.50. Example: 'nvidia_10k_ai_chips'",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Filing search query (e.g., 'nvidia_10k_ai_chips')"
                        }
                    },
                    "required": ["query"]
                }
            }
        ]
    
    def execute_tool(self, name: str, input: dict) -> str:
        """Execute a tool and return results."""
        if name == "search_prediction_markets":
            result = self.fetch_data("/api/v1/prediction-markets", {"query": input.get("query", "2026_midterms")})
        elif name == "search_crypto_data":
            result = self.fetch_data("/api/v1/crypto-data", {"token": input.get("token", "griffain")})
        elif name == "search_sec_filings":
            result = self.fetch_data("/api/v1/sec-filings", {"query": input.get("query", "nvidia_10k_ai_chips")})
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        return json.dumps(result, indent=2)
    
    def chat(self, user_message: str) -> str:
        """
        Main chat function — processes user query and returns response.
        """
        # Reset spending for new query
        self.spending = SpendingLog()
        self.budget_remaining = MAX_SPEND_PER_QUERY
        
        system_prompt = f"""You are fetchr, an AI research agent that autonomously purchases premium data to answer complex questions.

You have a budget of ${MAX_SPEND_PER_QUERY:.2f} per query. Before purchasing data:
1. Identify which data sources you need
2. Consider the cost vs. value
3. Purchase only what's necessary to answer the question

After gathering data, synthesize a comprehensive answer with citations to the sources you purchased.

Available data sources:
- Prediction Markets ($0.25): Political outcomes, economic forecasts
- Crypto/On-chain Data ($0.40): Token metrics, whale movements, DeFi data
- SEC Filings ($0.50): Parsed 10-K/10-Q with AI insights

Be efficient with the user's budget. Only purchase data that directly helps answer their question."""

        messages = [{"role": "user", "content": user_message}]
        
        # Initial request
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            tools=self.get_tools(),
            messages=messages
        )
        
        # Handle tool use loop
        while response.stop_reason == "tool_use":
            # Find tool use blocks
            tool_uses = [block for block in response.content if block.type == "tool_use"]
            
            # Execute each tool
            tool_results = []
            for tool_use in tool_uses:
                print(f"🔧 Using tool: {tool_use.name}")
                result = self.execute_tool(tool_use.name, tool_use.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": result
                })
            
            # Continue conversation with tool results
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})
            
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=system_prompt,
                tools=self.get_tools(),
                messages=messages
            )
        
        # Extract final text response
        final_response = ""
        for block in response.content:
            if hasattr(block, "text"):
                final_response += block.text
        
        # Append spending report
        final_response += f"\n\n---\n{self.spending.summary()}"
        
        return final_response


# CLI interface for testing
if __name__ == "__main__":
    agent = FetchrAgent()
    
    print("=" * 60)
    print("fetchr — AI Research Agent with x402 Payments")
    print(f"Budget: ${MAX_SPEND_PER_QUERY:.2f} per query")
    print("=" * 60)
    print()
    
    while True:
        try:
            query = input("Ask fetchr: ").strip()
            if not query:
                continue
            if query.lower() in ["exit", "quit", "q"]:
                break
                
            print("\n" + "-" * 40)
            response = agent.chat(query)
            print(response)
            print("-" * 40 + "\n")
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
