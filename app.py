import time
from collections import defaultdict, deque
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

API_URL = "https://api.coindcx.com/exchange/ticker"
REFRESH_SECONDS = 5
MAX_HISTORY_SECONDS = 60 * 60 + 30

st.set_page_config(
    page_title="CoinDCX Crypto Momentum",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
.block-container {padding-top: 1rem; padding-bottom: 2rem; max-width: 1100px;}
[data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 12px; border-radius: 12px;}
h1 {font-size: 1.65rem !important;}
.small-note {font-size: .82rem; opacity: .8;}
</style>
""", unsafe_allow_html=True)

st.title("📈 CoinDCX Crypto Momentum Scanner")
st.caption("Free starter version · Spot market ticker · Mobile-friendly dashboard")

if "price_history" not in st.session_state:
    st.session_state.price_history = defaultdict(lambda: deque())
if "last_data" not in st.session_state:
    st.session_state.last_data = []
if "last_fetch" not in st.session_state:
    st.session_state.last_fetch = None
if "fetch_error" not in st.session_state:
    st.session_state.fetch_error = None

st_autorefresh(interval=REFRESH_SECONDS * 1000, key="ticker_refresh")

@st.cache_data(ttl=3, show_spinner=False)
def fetch_ticker():
    response = requests.get(API_URL, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError("Unexpected ticker response from CoinDCX")
    return payload

now = time.time()
try:
    tickers = fetch_ticker()
    rows = []
    for item in tickers:
        market = str(item.get("market", "")).upper()
        price = pd.to_numeric(item.get("last_price"), errors="coerce")
        if not market or pd.isna(price) or price <= 0:
            continue
        # Keep USDT and INR spot pairs; filter out BTC/ETH-quoted markets for a clearer INR/USDT view.
        if not (market.endswith("USDT") or market.endswith("INR")):
            continue
        change24 = pd.to_numeric(item.get("change_24_hour"), errors="coerce")
        volume24 = pd.to_numeric(item.get("volume"), errors="coerce")
        row = {
            "Coin / Pair": market,
            "Price": float(price),
            "24h %": float(change24) if pd.notna(change24) else None,
            "24h Volume": float(volume24) if pd.notna(volume24) else None,
        }
        rows.append(row)
        hist = st.session_state.price_history[market]
        hist.append((now, float(price)))
        while hist and now - hist[0][0] > MAX_HISTORY_SECONDS:
            hist.popleft()

    st.session_state.last_data = rows
    st.session_state.last_fetch = datetime.now().astimezone()
    st.session_state.fetch_error = None
except Exception as exc:
    st.session_state.fetch_error = str(exc)

if st.session_state.fetch_error:
    st.error(f"Could not refresh CoinDCX data: {st.session_state.fetch_error}")
    st.info("Check your internet connection and try refreshing the page.")
    st.stop()

if not st.session_state.last_data:
    st.warning("Waiting for market ticker data…")
    st.stop()

def pct_change_from(history, seconds):
    if not history:
        return None
    current_t, current_p = history[-1]
    target_t = current_t - seconds
    candidates = [point for point in history if point[0] <= target_t]
    if not candidates:
        return None
    old_p = candidates[-1][1]
    return (current_p / old_p - 1) * 100 if old_p else None

records = []
for row in st.session_state.last_data:
    pair = row["Coin / Pair"]
    hist = st.session_state.price_history[pair]
    rec = dict(row)
    for label, secs in [("5m %", 300), ("15m %", 900), ("30m %", 1800), ("60m %", 3600)]:
        rec[label] = pct_change_from(hist, secs)
    rec["Samples"] = len(hist)
    records.append(rec)

df = pd.DataFrame(records)
last_fetch = st.session_state.last_fetch
st.caption(
    f"Markets loaded: {len(df):,} · Last successful update: "
    f"{last_fetch.strftime('%H:%M:%S %Z') if last_fetch else '—'} · "
    f"Refresh target: every {REFRESH_SECONDS} seconds"
)

# Show rolling periods only after enough local observation time has accumulated.
period_ready = {
    "5m %": any(pd.notna(x) for x in df["5m %"]),
    "15m %": any(pd.notna(x) for x in df["15m %"]),
    "30m %": any(pd.notna(x) for x in df["30m %"]),
    "60m %": any(pd.notna(x) for x in df["60m %"]),
}
ready_text = ", ".join(k.replace(" %", "") for k, v in period_ready.items() if v)
if ready_text:
    st.success(f"Rolling data ready for: {ready_text}")
else:
    st.info("Collecting a baseline. The 5-minute ranking becomes available after 5 minutes; longer windows unlock as the app remains open.")

tabs = st.tabs(["🟢 Bullish", "🔴 Bearish", "⚡ Early Watch", "📊 All Markets", "🤖 ChatGPT"])

def show_table(frame, cols):
    if frame.empty:
        st.info("Not enough rolling data yet. Keep this page open while it collects prices.")
        return
    view = frame[cols].copy()
    for c in [x for x in view.columns if x.endswith("%")]:
        view[c] = view[c].map(lambda x: f"{x:+.2f}%" if pd.notna(x) else "Collecting…")
    st.dataframe(view, use_container_width=True, hide_index=True)

with tabs[0]:
    st.subheader("Top 10 bullish pairs")
    bullish = df[df["5m %"].notna()].sort_values(["5m %", "15m %"], ascending=False).head(10)
    show_table(bullish, ["Coin / Pair", "Price", "5m %", "15m %", "30m %", "24h %"])
    st.caption("Ranked by observed 5-minute change, with longer windows shown when available.")

with tabs[1]:
    st.subheader("Top 10 bearish pairs")
    bearish = df[df["5m %"].notna()].sort_values(["5m %", "15m %"], ascending=True).head(10)
    show_table(bearish, ["Coin / Pair", "Price", "5m %", "15m %", "30m %", "24h %"])
    st.caption("Ranked by observed 5-minute decline. A decline alone is not a sell signal.")

with tabs[2]:
    st.subheader("Early momentum watch")
    # A watchlist, not a breakout prediction: moderate positive 5m change plus positive 15m direction,
    # avoiding the largest 5m spikes.
    watch = df[
        df["5m %"].between(0.05, 1.25, inclusive="both")
        & df["15m %"].gt(0)
    ].copy()
    watch = watch.sort_values(["15m %", "5m %"], ascending=False).head(10)
    show_table(watch, ["Coin / Pair", "Price", "5m %", "15m %", "30m %", "24h %"])
    st.caption("Experimental watchlist: modest positive 5m movement plus positive 15m movement. It does not confirm volume acceleration or predict breakouts.")

with tabs[3]:
    st.subheader("All tracked USDT and INR spot pairs")
    sort_col = st.selectbox("Sort markets by", ["24h %", "5m %", "15m %", "30m %", "60m %", "Coin / Pair"])
    all_view = df.sort_values(sort_col, ascending=(sort_col == "Coin / Pair"), na_position="last")
    show_table(all_view.head(300), ["Coin / Pair", "Price", "5m %", "15m %", "30m %", "60m %", "24h %", "24h Volume"])

with tabs[4]:
    st.subheader("Use ChatGPT for deeper analysis — free manual workflow")
    st.write("This app does not call a paid AI API. Copy the live shortlist below and paste it into your existing ChatGPT conversation.")
    combined = pd.concat([
        bullish.assign(Direction="Bullish"),
        bearish.assign(Direction="Bearish")
    ]).drop_duplicates(subset=["Coin / Pair"])
    export_cols = ["Direction", "Coin / Pair", "Price", "5m %", "15m %", "30m %", "60m %", "24h %", "24h Volume"]
    if not combined.empty:
        csv_data = combined[export_cols].to_csv(index=False)
        st.download_button("Download current shortlist (CSV)", csv_data, "coindcx_momentum_shortlist.csv", "text/csv")
        prompt = (
            "Analyse this CoinDCX spot-market momentum snapshot. Distinguish observed facts from hypotheses. "
            "Rank the strongest steady bullish and bearish movements; flag noisy spikes, insufficient history, "
            "and missing volume confirmation. Do not invent news, entry prices, targets, or stop-losses. "
            "Explain what additional confirmation is needed. Data (CSV):\n\n" + csv_data
        )
        st.text_area("Copy this prompt and paste into ChatGPT", prompt, height=260)
    else:
        st.info("The 5-minute shortlist will appear after five minutes of observation.")

st.divider()
st.markdown("**Important limitations**")
st.markdown("""
- Rolling 5/15/30/60-minute changes are built from prices observed since this app session started. Keep the page running to build history; longer windows take longer to unlock.
- This starter version uses public ticker data. It does **not** yet calculate true volume acceleration, RSI, MACD, VWAP, or order-book imbalance.
- CoinDCX ticker `volume` is a 24-hour market volume field; it is not treated here as short-term volume acceleration.
- No trading, account access, API secret, or financial transaction is involved. Signals are research aids, not recommendations.
""")
st.caption("Data source: CoinDCX public ticker endpoint · Refresh is best-effort and may be limited by network, browser, or free hosting.")
