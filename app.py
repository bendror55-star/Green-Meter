
# Green Meter - simple clean stock history checker
# Run with: streamlit run app.py
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta, timezone
import plotly.express as px

st.set_page_config(page_title="Green Meter", page_icon="🟢", layout="wide")

st.markdown("<h1 style='margin-bottom:0'>🟢 Green Meter</h1>", unsafe_allow_html=True)
st.caption("Check green/red days and sort daily % moves — last 5 days, month, year, or up to 5 years.")

# --- Sidebar controls
with st.sidebar:
    st.header("Settings")
    ticker = st.text_input("Ticker (e.g., AAPL, MSFT, NVDA)", value="AAPL").upper().strip()
    market_tz = st.selectbox("Market timezone (for display only)", ["Auto (exchange)", "America/New_York", "Europe/London", "Asia/Tokyo"], index=0)
    st.divider()
    period_choice = st.radio("Range", ["Last 5 trading days", "Last 1 month", "Last 1 year", "Last 5 years", "Custom"], index=1)
    # define date range
    today = datetime.utcnow().date()
    if period_choice == "Last 5 trading days":
        start_date = today - timedelta(days=21)  # fetch a bit more, then slice last 5 trading rows
        end_date = today
    elif period_choice == "Last 1 month":
        start_date = today - timedelta(days=31)
        end_date = today
    elif period_choice == "Last 1 year":
        start_date = today - timedelta(days=365)
        end_date = today
    elif period_choice == "Last 5 years":
        start_date = today - timedelta(days=365*5 + 2)  # small buffer for leap years
        end_date = today
    else:
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start date", value=today - timedelta(days=31), max_value=today)
        with col2:
            end_date = st.date_input("End date", value=today, max_value=today)
        if start_date > end_date:
            st.error("Start date must be before end date.")
    st.divider()
    green_def = st.radio("Define a green/red day by", ["Close vs Previous Close", "Close vs Open"], index=0,
                         help="You can choose the convention for green/red day calculation.")
    st.divider()
    show_prepost = st.checkbox("Include pre/post market if available", value=False)
    st.caption("Data from Yahoo Finance via yfinance. For education only — not investment advice.")

@st.cache_data(ttl=3600, show_spinner=False)
def load_history(ticker: str, start: datetime, end: datetime, include_prepost: bool):
    # yfinance needs strings for dates
    try:
        df = yf.download(ticker, start=str(start), end=str(end + timedelta(days=1)), progress=False, auto_adjust=False, prepost=include_prepost)
    except Exception as e:
        raise e
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.rename(columns=str.title)
    # Ensure we use regular market close by default (yfinance already returns one row per day)
    df.index = pd.to_datetime(df.index)
    df["Date"] = df.index.tz_localize(None)
    return df

def slice_last_n_trading_rows(df: pd.DataFrame, n: int) -> pd.DataFrame:
    if df.empty:
        return df
    return df.tail(n)

def compute_metrics(df: pd.DataFrame, green_def: str):
    if df.empty or len(df) < 1:
        return df, {}
    # Build returns based on user choice
    df = df.copy()
    df["Prev Close"] = df["Close"].shift(1)
    if green_def == "Close vs Previous Close":
        df["% Change"] = (df["Close"] / df["Prev Close"] - 1.0) * 100.0
        df["Green"] = df["Close"] > df["Prev Close"]
        df["Red"] = df["Close"] < df["Prev Close"]
    else:
        df["% Change"] = (df["Close"] / df["Open"] - 1.0) * 100.0
        df["Green"] = df["Close"] > df["Open"]
        df["Red"] = df["Close"] < df["Open"]
    df["Flat"] = ~(df["Green"] | df["Red"])
    # Round friendly
    df["% Change"] = df["% Change"].round(3)
    # Daily move in absolute
    df["Abs %"] = df["% Change"].abs().round(3)
    # Build metrics
    metrics = {
        "rows": int(len(df.dropna(subset=["Close"]))),
        "greens": int(df["Green"].sum()),
        "reds": int(df["Red"].sum()),
        "flats": int(df["Flat"].sum()),
        "avg_up_day_%": float(df.loc[df["Green"], "% Change"].mean()) if df["Green"].any() else np.nan,
        "avg_down_day_%": float(df.loc[df["Red"], "% Change"].mean()) if df["Red"].any() else np.nan,
        "max_up_%": float(df["% Change"].max()) if len(df) else np.nan,
        "max_down_%": float(df["% Change"].min()) if len(df) else np.nan,
    }
    return df, metrics

# --- Load data
df = load_history(ticker, start_date, end_date, show_prepost)

if df.empty:
    st.warning("No data returned. Check the ticker or pick a different date range.")
    st.stop()

# Special handling for the "last 5 trading days" preset
if period_choice == "Last 5 trading days":
    df = slice_last_n_trading_rows(df, 5)

df_calc, metrics = compute_metrics(df, green_def)

# --- Top summary
m1, m2, m3, m4 = st.columns(4)
m1.metric("Total days", metrics.get("rows", 0))
m2.metric("Green days", metrics.get("greens", 0))
m3.metric("Red days", metrics.get("reds", 0))
m4.metric("Flat days", metrics.get("flats", 0))

m5, m6, m7, m8 = st.columns(4)
m5.metric("Avg up day %", f"{metrics.get('avg_up_day_%', float('nan')):.3f}" if not np.isnan(metrics.get('avg_up_day_%', np.nan)) else "—")
m6.metric("Avg down day %", f"{metrics.get('avg_down_day_%', float('nan')):.3f}" if not np.isnan(metrics.get('avg_down_day_%', np.nan)) else "—")
m7.metric("Max up %", f"{metrics.get('max_up_%', float('nan')):.3f}" if not np.isnan(metrics.get('max_up_%', np.nan)) else "—")
m8.metric("Max down %", f"{metrics.get('max_down_%', float('nan')):.3f}" if not np.isnan(metrics.get('max_down_%', np.nan)) else "—")

st.divider()

# --- Line chart of Close
fig = px.line(df_calc, x="Date", y="Close", title=f"{ticker} Close Price")
st.plotly_chart(fig, use_container_width=True)

# --- Sortable moves table
st.subheader("Daily % moves")
st.caption("Click the column headers to sort. Use the filter below to quickly view top gainers/losers.")

colA, colB, colC = st.columns(3)
with colA:
    k_top = st.number_input("Top N up days", min_value=1, max_value=3650, value=10, step=1)
with colB:
    k_bot = st.number_input("Top N down days", min_value=1, max_value=3650, value=10, step=1)
with colC:
    dl = st.download_button("Download CSV", data=df_calc.to_csv(index=False).encode("utf-8"), file_name=f"{ticker}_green_meter.csv", mime="text/csv")

show_cols = ["Date", "Open", "High", "Low", "Close", "Volume", "% Change", "Green", "Red"]
st.dataframe(df_calc[show_cols].sort_values("Date", ascending=False), use_container_width=True, hide_index=True)

c1, c2 = st.columns(2)
with c1:
    st.markdown("**Top up days**")
    st.dataframe(df_calc.nlargest(int(k_top), "Percent Up Helper" if "Percent Up Helper" in df_calc.columns else "Abs %")[["Date", "% Change"]].sort_values("% Change", ascending=False), use_container_width=True, hide_index=True)
with c2:
    st.markdown("**Top down days**")
    st.dataframe(df_calc.nsmallest(int(k_bot), "% Change")[["Date", "% Change"]], use_container_width=True, hide_index=True)

# --- Footer
st.caption("Green Meter • Data: Yahoo Finance via yfinance • © You")
