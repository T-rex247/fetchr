"""
fetchr UI v2 — Data Marketplace with Source Selector
"""

import streamlit as st
import httpx
import json
from datetime import datetime

# API base URL
API_BASE = "http://localhost:8402"

# Page config
st.set_page_config(
    page_title="fetchr",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - Terminal aesthetic
st.markdown("""
<style>
    /* Dark background */
    .stApp {
        background-color: #0a0a0a;
        color: #e0e0e0;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #00ff88 !important;
        font-family: 'JetBrains Mono', 'SF Mono', monospace !important;
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #111111;
        border-right: 1px solid #222;
    }
    
    /* Inputs */
    .stTextInput input, .stTextArea textarea {
        background-color: #1a1a1a !important;
        color: #e0e0e0 !important;
        border: 1px solid #333 !important;
        font-family: 'JetBrains Mono', monospace !important;
    }
    
    /* Checkboxes */
    .stCheckbox {
        font-family: 'JetBrains Mono', monospace !important;
    }
    
    /* Metrics */
    [data-testid="stMetricValue"] {
        color: #00ff88 !important;
        font-family: 'JetBrains Mono', monospace !important;
    }
    
    /* Code blocks */
    code {
        background-color: #1a1a1a !important;
        color: #00ff88 !important;
    }
    
    /* Source card */
    .source-card {
        background-color: #1a1a1a;
        border: 1px solid #333;
        border-radius: 8px;
        padding: 12px;
        margin: 8px 0;
    }
    
    .source-price {
        color: #00ff88;
        font-weight: bold;
        font-size: 1.2em;
    }
    
    /* Payment banner */
    .payment-banner {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid #00ff88;
        border-radius: 8px;
        padding: 16px;
        margin: 16px 0;
    }
    
    /* Results */
    .result-box {
        background-color: #111;
        border-left: 3px solid #00ff88;
        padding: 16px;
        margin: 12px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "selected_sources" not in st.session_state:
    st.session_state.selected_sources = []
if "query_results" not in st.session_state:
    st.session_state.query_results = None
if "total_spent" not in st.session_state:
    st.session_state.total_spent = 0.0
if "payment_pending" not in st.session_state:
    st.session_state.payment_pending = None

# Data sources catalog
DATA_SOURCES = {
    "polymarket": {
        "name": "Polymarket",
        "category": "Prediction Markets",
        "price": 0.10,
        "description": "Live prediction market odds and volume",
        "icon": "🎯"
    },
    "kalshi": {
        "name": "Kalshi",
        "category": "Prediction Markets",
        "price": 0.10,
        "description": "Regulated prediction market data",
        "icon": "📊"
    },
    "coingecko": {
        "name": "CoinGecko",
        "category": "Crypto",
        "price": 0.08,
        "description": "Token prices, market data, community stats",
        "icon": "🦎"
    },
    "defillama": {
        "name": "DeFiLlama",
        "category": "DeFi",
        "price": 0.05,
        "description": "Protocol TVL, yields, chain data",
        "icon": "🦙"
    },
    "sec_edgar": {
        "name": "SEC EDGAR",
        "category": "Business/SEC",
        "price": 0.05,
        "description": "Company filings, 10-K, 10-Q, 8-K",
        "icon": "📑"
    },
    "alpha_vantage": {
        "name": "Alpha Vantage",
        "category": "Stock Market",
        "price": 0.10,
        "description": "Stock quotes, company fundamentals",
        "icon": "📈"
    },
    "newsdata": {
        "name": "NewsData.io",
        "category": "News",
        "price": 0.15,
        "description": "Breaking news and articles",
        "icon": "📰"
    }
}

# Header
st.markdown("# 🔍 fetchr")
st.markdown("*Data marketplace powered by x402 micropayments*")
st.markdown("---")

# Main layout
col_sources, col_query = st.columns([1, 2])

# Left column - Source selector
with col_sources:
    st.markdown("### 📦 Select Data Sources")
    
    # Group by category
    categories = {}
    for source_id, info in DATA_SOURCES.items():
        cat = info["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append((source_id, info))
    
    selected = []
    
    for category, sources in categories.items():
        st.markdown(f"**{category}**")
        
        for source_id, info in sources:
            checked = st.checkbox(
                f"{info['icon']} {info['name']} — ${info['price']:.2f}",
                key=f"source_{source_id}",
                help=info['description']
            )
            if checked:
                selected.append(source_id)
        
        st.markdown("")
    
    st.session_state.selected_sources = selected
    
    # Cost summary
    st.markdown("---")
    total_cost = sum(DATA_SOURCES[s]["price"] for s in selected)
    st.markdown(f"### 💰 Total: **${total_cost:.2f}**")
    
    if selected:
        st.markdown("**Selected:**")
        for s in selected:
            st.markdown(f"- {DATA_SOURCES[s]['name']}: ${DATA_SOURCES[s]['price']:.2f}")

# Right column - Query interface
with col_query:
    st.markdown("### 🔎 Your Query")
    
    query = st.text_area(
        "What do you want to research?",
        height=100,
        placeholder="e.g., What do prediction markets say about Fed rate cuts in 2026?"
    )
    
    # Example queries
    with st.expander("💡 Example queries by category"):
        st.markdown("""
        **Prediction Markets:**
        - "What are the odds on 2026 midterm elections?"
        - "Fed rate cut predictions"
        
        **Crypto/DeFi:**
        - "solana" (token data)
        - "aave" (protocol TVL)
        
        **Business/SEC:**
        - "NVDA" (NVIDIA filings)
        - "AAPL" (Apple filings)
        
        **Stock Market:**
        - "MSFT" (Microsoft quote)
        - "TSLA" (Tesla fundamentals)
        
        **News:**
        - "AI regulation"
        - "cryptocurrency legislation"
        """)
    
    # Run query button
    if st.button("🚀 Run Query", type="primary", disabled=not selected or not query):
        with st.spinner("Fetching data from selected sources..."):
            try:
                # First request - will get 402
                response = httpx.post(
                    f"{API_BASE}/api/v2/query",
                    json={
                        "sources": selected,
                        "query": query
                    },
                    timeout=60
                )
                
                if response.status_code == 402:
                    # Payment required
                    data = response.json()
                    payment = data.get("payment", {})
                    st.session_state.payment_pending = payment
                    
                    st.markdown("""
                    <div class="payment-banner">
                        <h3>💳 Payment Required</h3>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown(f"**Amount:** ${payment.get('amount')} USDC")
                    st.markdown(f"**Chain:** {payment.get('chain', 'solana').upper()}")
                    
                    st.markdown("**Breakdown:**")
                    for source, price in payment.get("breakdown", {}).items():
                        st.markdown(f"- {DATA_SOURCES[source]['name']}: ${price:.2f}")
                    
                    # Simulate payment button
                    if st.button("✅ Confirm Payment (Demo)", key="pay_btn"):
                        # Simulate payment
                        pay_response = httpx.post(
                            f"{API_BASE}/api/v2/pay",
                            json={"payment_id": payment.get("payment_id")},
                            timeout=30
                        )
                        
                        if pay_response.status_code == 200:
                            st.success("Payment confirmed!")
                            
                            # Retry query with payment
                            retry_response = httpx.post(
                                f"{API_BASE}/api/v2/query",
                                json={
                                    "sources": selected,
                                    "query": query,
                                    "payment_id": payment.get("payment_id")
                                },
                                timeout=60
                            )
                            
                            if retry_response.status_code == 200:
                                st.session_state.query_results = retry_response.json()
                                st.session_state.total_spent += float(payment.get("amount", 0))
                            else:
                                st.error(f"Query failed: {retry_response.status_code}")
                        else:
                            st.error("Payment failed")
                
                elif response.status_code == 200:
                    st.session_state.query_results = response.json()
                else:
                    st.error(f"Error: {response.status_code}")
                    
            except Exception as e:
                st.error(f"Connection error: {str(e)}")
                st.info("Make sure the API server is running: `python data-apis/server_v2.py`")

# Results display
if st.session_state.query_results:
    st.markdown("---")
    st.markdown("### 📊 Results")
    
    results = st.session_state.query_results
    
    st.markdown(f"**Query:** {results.get('query')}")
    st.markdown(f"**Total Cost:** {results.get('total_cost')}")
    st.markdown(f"**Sources Queried:** {results.get('sources_queried')}")
    
    # Display each source's results
    for source_id, data in results.get("results", {}).items():
        source_info = DATA_SOURCES.get(source_id, {"name": source_id, "icon": "📦"})
        
        with st.expander(f"{source_info['icon']} {source_info['name']} — ${source_info.get('price', 0):.2f}", expanded=True):
            if "error" in data:
                st.error(data["error"])
            else:
                st.json(data.get("data", data))

# Sidebar - Session stats
with st.sidebar:
    st.markdown("### 📈 Session Stats")
    st.metric("Total Spent", f"${st.session_state.total_spent:.2f}")
    st.metric("Sources Available", len(DATA_SOURCES))
    
    st.markdown("---")
    st.markdown("### ⚙️ Config")
    st.code(f"""
wallet: fetchr-user
chain: solana
protocol: x402 + OWS
api: {API_BASE}
    """)
    
    st.markdown("---")
    if st.button("🔄 Reset Session"):
        st.session_state.selected_sources = []
        st.session_state.query_results = None
        st.session_state.total_spent = 0.0
        st.session_state.payment_pending = None
        st.rerun()

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666; font-size: 12px;'>"
    "Built for the Open Wallet Standard Hackathon | x402 + OWS | fetchr.ai"
    "</div>",
    unsafe_allow_html=True
)
