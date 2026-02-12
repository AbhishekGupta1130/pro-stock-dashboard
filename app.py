import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import feedparser
import time

st.set_page_config(page_title="Pro Stock Dashboard", layout="wide")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 Login Required")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if username == "admin" and password == "1234":
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Invalid credentials")

    st.stop()

st.markdown("""
    <style>
    body { background-color: #0e1117; color: white; }
    .stMetric { background-color: #1c1f26; padding: 10px; border-radius: 10px; }
    </style>
""", unsafe_allow_html=True)

st.title("🚀 Pro Real-Time Stock Market Dashboard")

st.sidebar.header("⚙️ Settings")

stocks = st.sidebar.text_input(
    "Enter Stock Symbols (comma separated)",
    "AAPL,TSLA"
)

period = st.sidebar.selectbox(
    "Select Time Period",
    ["1mo", "3mo", "6mo", "1y", "5y"]
)

auto_refresh = st.sidebar.checkbox("Auto Refresh (30 sec)")

st.sidebar.header("💼 Portfolio Tracker")

portfolio_input = st.sidebar.text_area(
    "Enter portfolio (Example: AAPL:10, TSLA:5)",
    "AAPL:10"
)

portfolio_data = {}
for item in portfolio_input.split(","):
    try:
        stock_name, qty = item.split(":")
        portfolio_data[stock_name.strip().upper()] = int(qty)
    except:
        pass

total_value = 0

for stock_name, qty in portfolio_data.items():
    data = yf.download(stock_name, period="1d", progress=False)
    if not data.empty:
        close_series = data["Close"]
        if isinstance(close_series, pd.DataFrame):
            close_series = close_series.iloc[:, 0]
        price = float(close_series.iloc[-1])
        value = price * qty
        total_value += value
        st.sidebar.write(f"{stock_name}: ${value:.2f}")

st.sidebar.success(f"Total Portfolio Value: ${total_value:.2f}")

stock_list = [s.strip().upper() for s in stocks.split(",")]

for stock in stock_list:

    data = yf.download(stock, period=period, progress=False)

    if not data.empty:

        st.header(f"📊 {stock} Analysis")

        close_series = data["Close"]
        high_series = data["High"]
        low_series = data["Low"]
        volume_series = data["Volume"]

        if isinstance(close_series, pd.DataFrame):
            close_series = close_series.iloc[:, 0]
            high_series = high_series.iloc[:, 0]
            low_series = low_series.iloc[:, 0]
            volume_series = volume_series.iloc[:, 0]

        latest_price = float(close_series.iloc[-1])
        high_price = float(high_series.max())
        low_price = float(low_series.min())
        volume = int(volume_series.iloc[-1])

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Current Price", f"${latest_price:.2f}")
        col2.metric("Highest Price", f"${high_price:.2f}")
        col3.metric("Lowest Price", f"${low_price:.2f}")
        col4.metric("Volume", f"{volume:,}")

        delta = close_series.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.rolling(window=14).mean()
        avg_loss = loss.rolling(window=14).mean()
        rs = avg_gain / avg_loss
        data["RSI"] = 100 - (100 / (1 + rs))

        st.subheader("📈 Candlestick Chart")

        fig = go.Figure(data=[
            go.Candlestick(
                x=data.index,
                open=data['Open'],
                high=data['High'],
                low=data['Low'],
                close=data['Close']
            )
        ])

        fig.update_layout(template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("📉 RSI Indicator")

        fig_rsi = go.Figure()
        fig_rsi.add_trace(go.Scatter(
            x=data.index,
            y=data["RSI"],
            mode='lines',
            name="RSI"
        ))

        fig_rsi.add_hline(y=70)
        fig_rsi.add_hline(y=30)
        fig_rsi.update_layout(template="plotly_dark")

        st.plotly_chart(fig_rsi, use_container_width=True)

        st.download_button(
            label="📥 Download Data as CSV",
            data=data.to_csv().encode('utf-8'),
            file_name=f"{stock}_data.csv",
            mime="text/csv"
        )

    else:
        st.error(f"Invalid symbol: {stock}")

st.subheader("📰 Latest Market News")

news_url = "https://finance.yahoo.com/rss/"
feed = feedparser.parse(news_url)

for entry in feed.entries[:5]:
    st.markdown(f"**[{entry.title}]({entry.link})**")

if auto_refresh:
    time.sleep(30)
    st.rerun()