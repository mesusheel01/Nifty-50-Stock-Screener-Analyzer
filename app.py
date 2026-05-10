import streamlit as st
import yfinance as yf
import pandas as pd
import ta
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="Stock Analyzer", page_icon="📈")
st.title("📈 NSE Stock Analyzer")
st.caption("Enter any NSE stock or index to get instant analysis")

# Index mapping — user types simple name, we map to correct ticker
INDEX_MAP = {
    "NIFTY":      "^NSEI",
    "NIFTY50":    "^NSEI",
    "NIFTY 50":   "^NSEI",
    "BANKNIFTY":  "^NSEBANK",
    "BANK NIFTY": "^NSEBANK",
    "SENSEX":     "^BSESN",
    "NIFTYMIDCAP":"^NSEMDCP50",
    "FINNIFTY":   "^CNXFIN",
}

symbol_input = st.text_input(
    "Enter NSE Symbol or Index",
    placeholder="e.g. RELIANCE, TCS, NIFTY, BANKNIFTY, SENSEX"
)

if symbol_input:
    clean = symbol_input.strip().upper()

    if clean in INDEX_MAP:
        ticker = INDEX_MAP[clean]
        is_index = True
    else:
        ticker = clean + ".NS"
        is_index = False

    with st.spinner("Fetching data..."):
        df = yf.download(ticker,
                         start=datetime.now() - timedelta(days=365),
                         end=datetime.now(),
                         progress=False)

    if df.empty:
        st.error(f"'{clean}' not found! Try: RELIANCE, TCS, NIFTY, BANKNIFTY, SENSEX")
    else:
        close = df['Close'].squeeze()

        df['MA50']  = close.rolling(50).mean()
        df['MA200'] = close.rolling(200).mean()
        df['RSI']   = ta.momentum.RSIIndicator(close).rsi()

        current_price = round(float(close.iloc[-1]), 2)
        ma50          = round(float(df['MA50'].iloc[-1]), 2)
        ma200         = round(float(df['MA200'].iloc[-1]), 2)
        rsi           = round(float(df['RSI'].iloc[-1]), 2)

        # Signal logic
        if df['MA50'].iloc[-1] > df['MA200'].iloc[-1] and rsi < 70:
            signal        = "🟢 BUY"
            signal_reason = "Price above both MAs, RSI healthy"
        elif rsi > 75:
            signal        = "🔴 OVERBOUGHT"
            signal_reason = "RSI too high, possible correction"
        elif rsi < 30:
            signal        = "🟡 OVERSOLD"
            signal_reason = "RSI very low, possible bounce"
        else:
            signal        = "⚪ HOLD"
            signal_reason = "No clear signal right now"

        # Metric cards
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Current Price", f"₹{current_price:,}")
        col2.metric("50 Day MA",     f"₹{ma50:,}")
        col3.metric("200 Day MA",    f"₹{ma200:,}")
        col4.metric("RSI",           rsi)

        st.info(f"**Signal: {signal}** — {signal_reason}")

        # Price Chart
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df.index, y=close.values,
            name='Price', line=dict(color='#1D9E75', width=2)))
        fig.add_trace(go.Scatter(
            x=df.index, y=df['MA50'].values,
            name='50 MA', line=dict(color='#378ADD', width=1.5, dash='dash')))
        fig.add_trace(go.Scatter(
            x=df.index, y=df['MA200'].values,
            name='200 MA', line=dict(color='#D85A30', width=1.5, dash='dot')))

        fig.update_layout(
            title=f"{clean} — 1 Year Price Chart",
            xaxis_title="Date",
            yaxis_title="Price (₹)",
            height=450,
            hovermode='x unified')

        st.plotly_chart(fig, use_container_width=True)

        # RSI Chart
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=df.index, y=df['RSI'].values,
            name='RSI', line=dict(color='#7F77DD')))
        fig2.add_hline(y=70, line_dash="dash",
                       line_color="red",   annotation_text="Overbought (70)")
        fig2.add_hline(y=30, line_dash="dash",
                       line_color="green", annotation_text="Oversold (30)")
        fig2.update_layout(title="RSI Indicator", height=250)
        st.plotly_chart(fig2, use_container_width=True)

        # Stock info only for individual stocks
        if not is_index:
            info = yf.Ticker(ticker).info
            st.subheader("📊 Stock Info")
            col1, col2, col3 = st.columns(3)
            col1.metric("52W High", f"₹{info.get('fiftyTwoWeekHigh', 'N/A')}")
            col2.metric("52W Low",  f"₹{info.get('fiftyTwoWeekLow',  'N/A')}")
            pe = info.get('trailingPE')
            col3.metric("PE Ratio", round(pe, 2) if pe else 'N/A')
        else:
            st.info("ℹ️ PE Ratio / Stock Info is not available for indexes.")

        st.caption("⚠️ This is not financial advice. Always do your own research.")