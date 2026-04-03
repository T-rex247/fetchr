"""
SEC EDGAR API Client
FREE - Official government API
https://www.sec.gov/search-filings/edgar-application-programming-interfaces
Rate limit: 10 requests/second
"""

import httpx
from typing import Optional
from dataclasses import dataclass

BASE_URL = "https://data.sec.gov"
SUBMISSIONS_URL = "https://data.sec.gov/submissions"
FULL_TEXT_URL = "https://efts.sec.gov/LATEST/search-index"

@dataclass
class SECEdgarResult:
    success: bool
    data: dict
    cost: float = 0.08  # Our markup (free API but we add value)
    source: str = "SEC EDGAR"


class SECEdgarClient:
    def __init__(self):
        self.client = httpx.Client(timeout=30)
        # SEC requires User-Agent header
        self.headers = {
            "User-Agent": "fetchr research@fetchr.ai",
            "Accept-Encoding": "gzip, deflate",
        }
        self.cost_per_call = 0.08
    
    def get_company_filings(self, cik: str) -> SECEdgarResult:
        """Get recent filings for a company by CIK."""
        try:
            # Pad CIK to 10 digits
            cik_padded = cik.zfill(10)
            
            response = self.client.get(
                f"{SUBMISSIONS_URL}/CIK{cik_padded}.json",
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            filings = data.get("filings", {}).get("recent", {})
            
            # Get last 20 filings
            recent = []
            forms = filings.get("form", [])
            dates = filings.get("filingDate", [])
            accessions = filings.get("accessionNumber", [])
            descriptions = filings.get("primaryDocument", [])
            
            for i in range(min(20, len(forms))):
                recent.append({
                    "form": forms[i] if i < len(forms) else None,
                    "filing_date": dates[i] if i < len(dates) else None,
                    "accession": accessions[i] if i < len(accessions) else None,
                    "document": descriptions[i] if i < len(descriptions) else None,
                })
            
            return SECEdgarResult(
                success=True,
                data={
                    "cik": data.get("cik"),
                    "name": data.get("name"),
                    "ticker": data.get("tickers", [None])[0] if data.get("tickers") else None,
                    "sic": data.get("sic"),
                    "sic_description": data.get("sicDescription"),
                    "filings": recent,
                }
            )
        except Exception as e:
            return SECEdgarResult(
                success=False,
                data={"error": str(e)}
            )
    
    def search_companies(self, query: str) -> SECEdgarResult:
        """Search for companies by name or ticker."""
        try:
            # Use company tickers endpoint
            response = self.client.get(
                "https://www.sec.gov/cgi-bin/browse-edgar",
                params={
                    "action": "getcompany",
                    "company": query,
                    "type": "",
                    "dateb": "",
                    "owner": "include",
                    "count": 20,
                    "output": "atom",
                },
                headers=self.headers
            )
            response.raise_for_status()
            
            # Parse XML response (basic parsing)
            text = response.text
            companies = []
            
            # Extract company info from atom feed
            import re
            entries = re.findall(r'<entry>(.*?)</entry>', text, re.DOTALL)
            for entry in entries[:10]:
                title_match = re.search(r'<title>(.*?)</title>', entry)
                cik_match = re.search(r'CIK=(\d+)', entry)
                if title_match:
                    companies.append({
                        "name": title_match.group(1),
                        "cik": cik_match.group(1) if cik_match else None,
                    })
            
            return SECEdgarResult(
                success=True,
                data={"query": query, "results": companies}
            )
        except Exception as e:
            return SECEdgarResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_filing_content(self, accession: str, cik: str) -> SECEdgarResult:
        """Get the content of a specific filing."""
        try:
            # Format accession number
            accession_formatted = accession.replace("-", "")
            cik_padded = cik.zfill(10)
            
            # Get filing index
            response = self.client.get(
                f"https://www.sec.gov/Archives/edgar/data/{cik_padded}/{accession_formatted}/index.json",
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            # Find primary document
            items = data.get("directory", {}).get("item", [])
            primary_doc = None
            for item in items:
                name = item.get("name", "")
                if name.endswith(".htm") or name.endswith(".html"):
                    if "10-k" in name.lower() or "10-q" in name.lower() or "8-k" in name.lower():
                        primary_doc = name
                        break
            
            if not primary_doc and items:
                # Just get first htm file
                for item in items:
                    if item.get("name", "").endswith((".htm", ".html")):
                        primary_doc = item.get("name")
                        break
            
            return SECEdgarResult(
                success=True,
                data={
                    "accession": accession,
                    "cik": cik,
                    "documents": [{"name": i.get("name"), "size": i.get("size")} for i in items[:10]],
                    "primary_document": primary_doc,
                    "url": f"https://www.sec.gov/Archives/edgar/data/{cik_padded}/{accession_formatted}/{primary_doc}" if primary_doc else None,
                }
            )
        except Exception as e:
            return SECEdgarResult(
                success=False,
                data={"error": str(e)}
            )
    
    def get_company_facts(self, cik: str) -> SECEdgarResult:
        """Get XBRL facts/financials for a company."""
        try:
            cik_padded = cik.zfill(10)
            
            response = self.client.get(
                f"{BASE_URL}/api/xbrl/companyfacts/CIK{cik_padded}.json",
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            
            # Extract key metrics from us-gaap
            facts = data.get("facts", {}).get("us-gaap", {})
            
            key_metrics = {}
            for metric in ["Revenues", "NetIncomeLoss", "Assets", "StockholdersEquity", "EarningsPerShareBasic"]:
                if metric in facts:
                    units = facts[metric].get("units", {})
                    for unit_type, values in units.items():
                        if values:
                            # Get most recent value
                            recent = sorted(values, key=lambda x: x.get("end", ""), reverse=True)
                            if recent:
                                key_metrics[metric] = {
                                    "value": recent[0].get("val"),
                                    "unit": unit_type,
                                    "period_end": recent[0].get("end"),
                                    "form": recent[0].get("form"),
                                }
            
            return SECEdgarResult(
                success=True,
                data={
                    "cik": data.get("cik"),
                    "entity_name": data.get("entityName"),
                    "key_metrics": key_metrics,
                }
            )
        except Exception as e:
            return SECEdgarResult(
                success=False,
                data={"error": str(e)}
            )


# Common CIKs for demo
COMMON_CIKS = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "GOOGL": "0001652044",
    "AMZN": "0001018724",
    "NVDA": "0001045810",
    "META": "0001326801",
    "TSLA": "0001318605",
}


if __name__ == "__main__":
    client = SECEdgarClient()
    result = client.get_company_filings(COMMON_CIKS["NVDA"])
    print(result)
