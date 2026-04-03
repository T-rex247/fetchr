"""
NewsData.io API Client
Paid: $0.006/credit (50 articles/credit)
https://newsdata.io/documentation
"""

import httpx
import os
from typing import Optional
from dataclasses import dataclass

BASE_URL = "https://newsdata.io/api/1"

@dataclass
class NewsDataResult:
    success: bool
    data: dict
    cost: float = 0.10  # Our markup
    source: str = "NewsData.io"


class NewsDataClient:
    def __init__(self, api_key: Optional[str] = None):
        self.client = httpx.Client(timeout=30)
        self.api_key = api_key or os.getenv("NEWSDATA_API_KEY")
        self.cost_per_call = 0.10
    
    def search_news(self, query: str, language: str = "en", size: int = 10) -> NewsDataResult:
        """Search for news articles."""
        if not self.api_key:
            return NewsDataResult(
                success=False,
                data={"error": "API key required. Set NEWSDATA_API_KEY environment variable."}
            )
        
        try:
            response = self.client.get(
                f"{BASE_URL}/news",
                params={
                    "apikey": self.api_key,
                    "q": query,
                    "language": language,
                    "size": size,
                }
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") != "success":
                return NewsDataResult(
                    success=False,
                    data={"error": data.get("results", {}).get("message", "Unknown error")}
                )
            
            articles = []
            for article in data.get("results", []):
                articles.append({
                    "title": article.get("title"),
                    "description": article.get("description", "")[:300] if article.get("description") else None,
                    "source": article.get("source_id"),
                    "url": article.get("link"),
                    "published": article.get("pubDate"),
                    "category": article.get("category", []),
                    "country": article.get("country", []),
                })
            
            return NewsDataResult(
                success=True,
                data={
                    "query": query,
                    "total_results": data.get("totalResults", 0),
                    "articles": articles,
                }
            )
        except Exception as e:
            return NewsDataResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_latest(self, category: Optional[str] = None, language: str = "en", size: int = 10) -> NewsDataResult:
        """Get latest news, optionally filtered by category."""
        if not self.api_key:
            return NewsDataResult(
                success=False,
                data={"error": "API key required"}
            )
        
        try:
            params = {
                "apikey": self.api_key,
                "language": language,
                "size": size,
            }
            if category:
                params["category"] = category
            
            response = self.client.get(f"{BASE_URL}/news", params=params)
            response.raise_for_status()
            data = response.json()
            
            articles = []
            for article in data.get("results", []):
                articles.append({
                    "title": article.get("title"),
                    "description": article.get("description", "")[:300] if article.get("description") else None,
                    "source": article.get("source_id"),
                    "url": article.get("link"),
                    "published": article.get("pubDate"),
                })
            
            return NewsDataResult(
                success=True,
                data={
                    "category": category,
                    "articles": articles,
                }
            )
        except Exception as e:
            return NewsDataResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_crypto_news(self, size: int = 10) -> NewsDataResult:
        """Get cryptocurrency news."""
        return self.search_news("cryptocurrency OR bitcoin OR ethereum OR crypto", size=size)
    
    def get_ai_news(self, size: int = 10) -> NewsDataResult:
        """Get AI/technology news."""
        return self.search_news("artificial intelligence OR AI OR machine learning", size=size)


# Mock data for demo when no API key
MOCK_NEWS = {
    "ai_regulation": [
        {
            "title": "EU AI Act Implementation Begins with New Compliance Requirements",
            "description": "European companies face new compliance deadlines as the EU AI Act enters its implementation phase...",
            "source": "Reuters",
            "published": "2026-04-01",
            "url": "https://reuters.com/ai-act-implementation",
        },
        {
            "title": "US Congress Debates New AI Safety Legislation",
            "description": "Bipartisan efforts to regulate AI systems gain momentum as lawmakers propose new safety standards...",
            "source": "Bloomberg",
            "published": "2026-04-01",
            "url": "https://bloomberg.com/ai-safety-congress",
        },
        {
            "title": "China Releases Updated AI Governance Framework",
            "description": "New guidelines aim to balance innovation with safety in domestic AI development...",
            "source": "SCMP",
            "published": "2026-03-31",
            "url": "https://scmp.com/china-ai-framework",
        },
    ]
}


class MockNewsDataClient:
    """Mock client for demo without API key."""
    
    def __init__(self):
        self.cost_per_call = 0.10
    
    def search_news(self, query: str, **kwargs) -> NewsDataResult:
        # Return mock data based on query
        if "ai" in query.lower() or "regulation" in query.lower():
            return NewsDataResult(
                success=True,
                data={
                    "query": query,
                    "total_results": 3,
                    "articles": MOCK_NEWS["ai_regulation"],
                    "_mock": True,
                }
            )
        
        return NewsDataResult(
            success=True,
            data={
                "query": query,
                "total_results": 0,
                "articles": [],
                "_mock": True,
            }
        )


if __name__ == "__main__":
    # Use mock if no API key
    api_key = os.getenv("NEWSDATA_API_KEY")
    if api_key:
        client = NewsDataClient(api_key)
    else:
        client = MockNewsDataClient()
    
    result = client.search_news("artificial intelligence regulation")
    print(result)
