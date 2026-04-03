"""
fetchr UI — Onchain Intelligence Agent
OWS Hackathon Track #05: The Observatory
"""

import streamlit as st
import sys
import os
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sources.data_sources import DataSourceManager, DATA_SOURCES, Category, CATEGORY_NAMES
from gateway.x402_gateway import SpendingPolicy

# Demo wallet
DEMO_WALLET = "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"  # vitalik.eth
DEMO_SOURCES = ["token_price", "wallet_balances", "wallet_transactions"]

# Page config
st.set_page_config(
    page_title="fetchr",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Clean Apple-style CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    .stApp {
        background: #f5f5f7;
        font-family: 'Inter', -apple-system, sans-serif;
    }
    
    #MainMenu, footer, header {visibility: hidden;}
    
    .hero {
        text-align: center;
        padding: 30px 0 20px;
    }
    
    .hero h1 {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1d1d1f;
        margin: 0;
    }
    
    .hero p {
        color: #86868b;
        margin: 8px 0;
    }
    
    .badge {
        display: inline-block;
        background: #1d1d1f;
        color: white;
        padding: 4px 12px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    
    .source-row {
        background: white;
        border-radius: 12px;
        padding: 12px 16px;
        margin: 6px 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border: 1px solid #e5e5e5;
    }
    
    .source-row:hover {
        border-color: #007aff;
    }
    
    .source-row.success {
        border-left: 3px solid #34c759;
    }
    
    .source-row.error {
        border-left: 3px solid #ff3b30;
    }
    
    .price-pill {
        background: linear-gradient(135deg, #007aff, #5856d6);
        color: white;
        padding: 4px 10px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
    }
    
    .stat-box {
        background: white;
        border-radius: 16px;
        padding: 20px;
        text-align: center;
        border: 1px solid #e5e5e5;
    }
    
    .stat-value {
        font-size: 28px;
        font-weight: 700;
        color: #1d1d1f;
    }
    
    .stat-value.green { color: #34c759; }
    .stat-value.blue { color: #007aff; }
    .stat-value.red { color: #ff3b30; }
    
    .stat-label {
        font-size: 12px;
        color: #86868b;
        margin-top: 4px;
        text-transform: uppercase;
    }
    
    .section-title {
        font-size: 13px;
        font-weight: 600;
        color: #86868b;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin: 16px 0 8px;
    }
    
    .data-result {
        background: #f5f5f7;
        border-radius: 8px;
        padding: 12px;
        font-family: 'SF Mono', monospace;
        font-size: 13px;
        margin-top: 8px;
    }
    
    .summary-card {
        background: white;
        border-radius: 16px;
        padding: 16px 20px;
        border: 1px solid #e5e5e5;
        margin: 8px 0;
    }
    
    .summary-row {
        display: flex;
        justify-content: space-between;
        padding: 8px 0;
        border-bottom: 1px solid #f0f0f0;
    }
    
    .summary-row:last-child {
        border-bottom: none;
    }
</style>
""", unsafe_allow_html=True)

# Initialize state
if "manager" not in st.session_state:
    st.session_state.manager = DataSourceManager()

if "policy" not in st.session_state:
    st.session_state.policy = SpendingPolicy(
        session_budget=5.0,
        max_per_query=0.50,
        auto_approve_threshold=0.10,
        max_per_minute=2.0,
        category_limits={},
    )
    st.session_state.manager.set_policy(st.session_state.policy)

if "selected_sources" not in st.session_state:
    st.session_state.selected_sources = []

if "results" not in st.session_state:
    st.session_state.results = None

if "chain" not in st.session_state:
    st.session_state.chain = "ethereum"

if "show_welcome" not in st.session_state:
    st.session_state.show_welcome = True

if "demo_running" not in st.session_state:
    st.session_state.demo_running = False

# Welcome Modal
if st.session_state.show_welcome:
    st.markdown("")
    st.markdown("")
    
    col_left, col_center, col_right = st.columns([1, 2, 1])
    
    with col_center:
        st.markdown("""
        <div style="background: white; border-radius: 20px; padding: 30px; text-align: center; box-shadow: 0 10px 40px rgba(0,0,0,0.1);">
            <h2 style="margin:0; font-size: 28px;">◉ fetchr</h2>
            <p style="color: #666; margin: 10px 0 20px;"><strong>Agent Treasury Wallet</strong><br>Policy-controlled spending for AI agents</p>
            <div style="text-align: left; background: #f5f5f7; border-radius: 12px; padding: 16px 20px; margin: 20px 0;">
                <p style="margin: 8px 0;">1. <strong>Set policies</strong> — budgets, limits, approvals</p>
                <p style="margin: 8px 0;">2. <strong>Query data</strong> — wallets, tokens, transactions</p>
                <p style="margin: 8px 0;">3. <strong>Policy engine</strong> — auto-approve or deny</p>
                <p style="margin: 8px 0;">4. <strong>Audit trail</strong> — every payment logged</p>
            </div>
            <p><span style="background:#1d1d1f;color:white;padding:4px 10px;border-radius:4px;font-size:11px;">ALLIUM</span> <span style="background:#1d1d1f;color:white;padding:4px 10px;border-radius:4px;font-size:11px;">x402</span></p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("")
        
        c1, c2 = st.columns(2)
        with c1:
            if st.button("▶ Run Demo", type="primary", use_container_width=True):
                st.session_state.show_welcome = False
                st.session_state.demo_running = True
                st.rerun()
        with c2:
            if st.button("Start Fresh", use_container_width=True):
                st.session_state.show_welcome = False
                st.rerun()
    
    st.stop()

# Run demo if triggered
if st.session_state.demo_running:
    st.session_state.demo_running = False
    # Pre-select demo sources
    for sid in DEMO_SOURCES:
        st.session_state[f"s_{sid}"] = True
    # Run demo query
    results = st.session_state.manager.multi_query(
        DEMO_SOURCES, DEMO_WALLET, chain="ethereum"
    )
    st.session_state.results = results
    st.session_state.selected_sources = DEMO_SOURCES

# Header
st.markdown("""
<div class="hero">
    <h1>◉ fetchr</h1>
    <p>Onchain Intelligence · Policy-Controlled · x402</p>
    <span class="badge">POWERED BY ALLIUM</span>
</div>
""", unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3 = st.tabs(["Query", "Policy", "Audit"])

# ========== QUERY TAB ==========
with tab1:
    left, right = st.columns([1, 2])
    
    with left:
        st.markdown('<div class="section-title">Chain</div>', unsafe_allow_html=True)
        st.session_state.chain = st.selectbox(
            "chain", ["ethereum", "base", "solana", "arbitrum", "polygon"],
            label_visibility="collapsed"
        )
        
        st.markdown('<div class="section-title">Wallet Intelligence</div>', unsafe_allow_html=True)
        selected = []
        
        for sid in ["wallet_balances", "wallet_transactions", "wallet_pnl"]:
            source = DATA_SOURCES[sid]
            c1, c2 = st.columns([4, 1])
            with c1:
                if st.checkbox(source.name, key=f"s_{sid}"):
                    selected.append(sid)
            with c2:
                st.markdown(f"**${source.cost:.2f}**")
        
        st.markdown('<div class="section-title">Token Prices</div>', unsafe_allow_html=True)
        
        for sid in ["token_price", "price_history", "token_search"]:
            source = DATA_SOURCES[sid]
            c1, c2 = st.columns([4, 1])
            with c1:
                if st.checkbox(source.name, key=f"s_{sid}"):
                    selected.append(sid)
            with c2:
                st.markdown(f"**${source.cost:.2f}**")
        
        st.markdown('<div class="section-title">Risk & Compliance</div>', unsafe_allow_html=True)
        
        for sid in ["holdings_analysis", "wallet_screen", "tx_export"]:
            source = DATA_SOURCES[sid]
            c1, c2 = st.columns([4, 1])
            with c1:
                if st.checkbox(source.name, key=f"s_{sid}"):
                    selected.append(sid)
            with c2:
                st.markdown(f"**${source.cost:.2f}**")
        
        st.session_state.selected_sources = selected
        
        # Summary
        total = st.session_state.manager.estimate_cost(selected)
        summary = st.session_state.manager.gateway.get_spending_summary()
        
        st.markdown("---")
        st.markdown(f"**Estimated:** ${total:.2f}")
        st.markdown(f"**Budget left:** ${summary['remaining_budget']:.2f}")
    
    with right:
        st.markdown("### Query Onchain Data")
        
        query = st.text_input(
            "query",
            placeholder="Wallet address (0x...) or token (ETH, USDC)",
            label_visibility="collapsed"
        )
        
        if st.button("Run Query", type="primary", disabled=not query or not selected):
            with st.spinner("Fetching..."):
                results = st.session_state.manager.multi_query(
                    selected, query, chain=st.session_state.chain
                )
                st.session_state.results = results
        
        # Pending approvals
        pending = st.session_state.manager.get_pending_approvals()
        if pending:
            st.warning("Approval required")
            for pid, payment in pending.items():
                st.markdown(f"**{payment.source}** — ${payment.amount:.2f}")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Approve", key=f"ap_{pid}"):
                        st.session_state.manager.approve_payment(pid, True)
                        st.rerun()
                with c2:
                    if st.button("Reject", key=f"rj_{pid}"):
                        st.session_state.manager.approve_payment(pid, False)
                        st.rerun()
        
        # Results
        if st.session_state.results:
            r = st.session_state.results
            
            st.markdown("---")
            
            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-value blue">${r['total_cost']:.2f}</div>
                    <div class="stat-label">Cost</div>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-value green">{r['approved_count']}</div>
                    <div class="stat-label">Approved</div>
                </div>
                """, unsafe_allow_html=True)
            with c3:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-value red">{r['denied_count']}</div>
                    <div class="stat-label">Denied</div>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("")
            
            for sid, result in r["results"].items():
                source = DATA_SOURCES[sid]
                
                if result.get("success"):
                    st.markdown(f"""
                    <div class="source-row success">
                        <span>✓ <strong>{source.name}</strong></span>
                        <span class="price-pill">${result['cost']:.2f}</span>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    data = result.get("data", {})
                    
                    if sid == "token_price" and data:
                        items = data.get("items", [])
                        if items:
                            price = items[0].get("price", 0)
                            st.markdown(f'<div class="data-result">Price: ${price:,.4f}</div>', unsafe_allow_html=True)
                    
                    elif sid == "wallet_balances" and data:
                        items = data.get("items", [])[:5]
                        if items:
                            lines = [f"{b.get('symbol','?')}: {float(b.get('balance',0)):,.4f}" for b in items]
                            st.markdown(f'<div class="data-result">{" | ".join(lines)}</div>', unsafe_allow_html=True)
                    
                    elif sid == "wallet_transactions" and data:
                        items = data.get("items", [])[:3]
                        if items:
                            lines = [f"{tx.get('hash','')[:12]}... ({tx.get('activity_type','tx')})" for tx in items]
                            st.markdown(f'<div class="data-result">{" | ".join(lines)}</div>', unsafe_allow_html=True)
                    
                    else:
                        with st.expander("View data"):
                            st.json(data)
                
                else:
                    st.markdown(f"""
                    <div class="source-row error">
                        <span>✗ <strong>{source.name}</strong></span>
                        <span style="color:#ff3b30;font-size:12px;">{result.get('error','Denied')[:40]}</span>
                    </div>
                    """, unsafe_allow_html=True)

# ========== POLICY TAB ==========
with tab2:
    st.markdown("### Spending Policy")
    
    c1, c2 = st.columns(2)
    
    with c1:
        budget = st.slider("Session Budget", 1.0, 50.0, st.session_state.policy.session_budget, 0.5, format="$%.2f")
        max_q = st.slider("Max Per Query", 0.05, 2.0, st.session_state.policy.max_per_query, 0.05, format="$%.2f")
        auto = st.slider("Auto-Approve Under", 0.01, 1.0, st.session_state.policy.auto_approve_threshold, 0.01, format="$%.2f")
        velocity = st.slider("Max Per Minute", 0.5, 10.0, st.session_state.policy.max_per_minute, 0.5, format="$%.2f")
    
    with c2:
        st.markdown("**Category Limits**")
        cat_limits = {}
        for cat in Category:
            name = CATEGORY_NAMES.get(cat, cat.value)
            val = st.number_input(name, 0.0, 20.0, 2.0, 0.25, key=f"cl_{cat.value}")
            if val > 0:
                cat_limits[cat.value] = val
    
    if st.button("Save Policy", type="primary"):
        st.session_state.policy = SpendingPolicy(
            session_budget=budget,
            max_per_query=max_q,
            auto_approve_threshold=auto,
            max_per_minute=velocity,
            category_limits=cat_limits,
        )
        st.session_state.manager.set_policy(st.session_state.policy)
        st.success("Saved")

# ========== AUDIT TAB ==========
with tab3:
    st.markdown("### Audit Log")
    
    summary = st.session_state.manager.gateway.get_spending_summary()
    
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Spent", f"${summary['total_spent']:.2f}")
    with c2:
        st.metric("Remaining", f"${summary['remaining_budget']:.2f}")
    with c3:
        st.metric("Transactions", summary['transaction_count'])
    
    st.markdown("---")
    
    log = st.session_state.manager.get_audit_log()
    
    if log:
        for e in reversed(log):
            status = e['status']
            icon = "✓" if status in ['paid','simulated','approved'] else "✗"
            color = "#34c759" if status in ['paid','simulated','approved'] else "#ff3b30"
            
            st.markdown(f"""
            <div class="source-row">
                <span style="color:{color}">{icon}</span>
                <strong>{e['source']}</strong>
                <span style="color:#86868b;font-size:12px;">{e['timestamp'][:16]}</span>
                <span class="price-pill">${e['amount']:.2f}</span>
            </div>
            """, unsafe_allow_html=True)
        
        st.download_button(
            "Export JSON",
            json.dumps(log, indent=2),
            f"fetchr_audit_{datetime.now().strftime('%Y%m%d')}.json"
        )
    else:
        st.info("No transactions yet")
    
    if st.button("Reset Session"):
        st.session_state.manager = DataSourceManager()
        st.session_state.manager.set_policy(st.session_state.policy)
        st.session_state.results = None
        st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align:center;color:#86868b;font-size:12px;">
<strong>fetchr</strong> · OWS Hackathon Track #05 · <span class="badge">ALLIUM</span>
</div>
""", unsafe_allow_html=True)
