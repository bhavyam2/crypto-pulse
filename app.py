import streamlit as st
import yfinance as yf # New stock library
import pandas as pd

# 1. Page Setup
st.set_page_config(page_title="EquityPulse", page_icon="📈", layout="wide")

# 2. The Stock Data Engine
def get_stock_info(ticker_symbol):
    try:
        # Create a "Ticker" object
        stock = yf.Ticker(ticker_symbol)
        
        # Get the latest price data
        # 'period="1d"' gets today's data; 'history()' returns a DataFrame
        data = stock.history(period="1d")
        
        if data.empty:
            return None
            
        current_price = data['Close'].iloc[-1]
        open_price = data['Open'].iloc[-1]
        change = current_price - open_price
        pct_change = (change / open_price) * 100
        
        return {
            "price": current_price,
            "change": pct_change,
            "name": stock.info.get('longName', ticker_symbol)
        }
    except Exception as e:
        st.error(f"Error fetching {ticker_symbol}: {e}")
        return None

# 3. Sidebar Setup
with st.sidebar:
    st.title("🛡️ Equity Settings")
    user_ticker = st.text_input("Enter Stock Ticker (e.g., AAPL, NVDA, MSFT)", value="AAPL").upper()
    refresh_button = st.button("Fetch Stock Data")

# 4. Main Body
st.title("🏛️ EquityPulse: Stock Tracker")

if refresh_button:
    result = get_stock_info(user_ticker)
    
    if result:
        # Display the Header
        st.subheader(f"{result['name']} ({user_ticker})")
        
        # Display the Metrics
        col1, col2 = st.columns(2)
        col1.metric(label="Current Price", value=f"${result['price']:.2f}")
        col2.metric(label="Daily Change", value=f"{result['change']:.2f}%", delta=f"{result['change']:.2f}%")
        
        st.success(f"Data for {user_ticker} is live.")
    else:
        st.warning("Could not find that ticker. Please check the symbol and try again.")
else:
    st.info("Enter a ticker in the sidebar and click 'Fetch' to begin.")