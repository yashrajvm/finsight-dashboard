import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

# --- Page Config ---
st.set_page_config(page_title="FinSight | Retail Quant", page_icon="📈", layout="wide")

# --- Header Section ---
st.title("📈 FinSight: Real-Time Quantitative Risk Dashboard")
st.markdown("""
**Built by Yashraj Molawade (CFA L2, IIT/IIM)**
*A retail-focused tool democratizing institutional-grade risk metrics.*
""")

# --- Sidebar: User Input ---
st.sidebar.header("Configuration")
ticker_input = st.sidebar.text_input("Enter NSE Ticker (e.g., RELIANCE.NS)", value="RELIANCE.NS")
period = st.sidebar.selectbox("Analysis Period", ["1mo", "3mo", "6mo", "1y", "5y"], index=3)

# --- Helper Functions ---
def get_data(ticker, period):
    """Fetches historical data from Yahoo Finance"""
    try:
        # Using yfinance download to get data
        data = yf.download(ticker, period=period, progress=False)
        return data
    except Exception as e:
        return None

def calculate_metrics(df):
    """Calculates quant metrics: Volatility, RSI, SMA"""
    # Create a copy to avoid SettingWithCopyWarning
    df = df.copy()
    
    # 1. Daily Returns
    # Handle multi-level columns if present (yfinance update)
    if isinstance(df.columns, pd.MultiIndex):
        close_col = df['Close'].iloc[:, 0]  # Take the first column if multi-index
    else:
        close_col = df['Close']
        
    df['Returns'] = close_col.pct_change()
    
    # 2. Volatility (Annualized Standard Deviation)
    volatility = df['Returns'].std() * np.sqrt(252)
    
    # 3. Simple Moving Average (50 Day)
    df['SMA_50'] = close_col.rolling(window=50).mean()
    
    # 4. RSI (Relative Strength Index) - Simple Implementation
    delta = close_col.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    
    # Avoid division by zero
    rs = gain / loss.replace(0, np.nan)
    df['RSI'] = 100 - (100 / (1 + rs))
    
    return df, volatility

# --- Main Execution ---
if ticker_input:
    with st.spinner('Fetching market data...'):
        data = get_data(ticker_input, period)
    
    if data is not None and not data.empty:
        # Calculate Metrics
        try:
            data, vol = calculate_metrics(data)
            
            # Handle accessing latest values safely
            if isinstance(data['Close'], pd.DataFrame):
                 current_price = data['Close'].iloc[-1].iloc[0]
                 prev_price = data['Close'].iloc[-2].iloc[0]
            else:
                 current_price = data['Close'].iloc[-1]
                 prev_price = data['Close'].iloc[-2]

            daily_return = (current_price - prev_price) / prev_price
            latest_rsi = data['RSI'].iloc[-1]
            
            # --- Dashboard Layout ---
            
            # Row 1: Key Metrics
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Current Price", f"₹{current_price:.2f}", f"{daily_return:.2%}")
            col2.metric("Annualized Volatility (Risk)", f"{vol:.2%}", delta_color="inverse")
            
            # Handle NaN RSI (e.g., first 14 days)
            rsi_display = f"{latest_rsi:.1f}" if not np.isnan(latest_rsi) else "N/A"
            col3.metric("RSI (14-Day)", rsi_display)
            
            # Logic for Signal
            signal = "HOLD"
            color = "gray" # default streamlit color doesn't support 'off', using gray or neutral
            
            if not np.isnan(latest_rsi):
                if latest_rsi < 30:
                    signal = "BUY (Oversold)"
                    color = "green"
                elif latest_rsi > 70:
                    signal = "SELL (Overbought)"
                    color = "red"
                
            col4.markdown(f"**Quant Signal:** :{color}[{signal}]")

            # Row 2: Charts
            st.subheader(f"Price Trend & SMA ({ticker_input})")
            
            # Prepare chart data - ensure single level columns for simple charting
            chart_data = pd.DataFrame()
            if isinstance(data.columns, pd.MultiIndex):
                 chart_data['Close'] = data['Close'].iloc[:, 0]
                 chart_data['SMA_50'] = data['SMA_50']
            else:
                 chart_data = data[['Close', 'SMA_50']]
                 
            st.line_chart(chart_data)
            
            # Row 3: Data Table (Optional)
            with st.expander("View Historical Data"):
                st.dataframe(data.tail(10))
        except Exception as e:
             st.error(f"An error occurred during calculation: {e}")
            
    else:
        st.error(f"Ticker '{ticker_input}' not found or no data available. Please try 'TCS.NS', 'INFY.NS', or 'SBIN.NS'.")

else:
    st.info("Please enter a ticker symbol in the sidebar to begin.")