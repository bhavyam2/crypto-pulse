import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
from datetime import datetime
from supabase import create_client, Client
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# 1. Page Setup
st.set_page_config(page_title="CryptoPulse", page_icon="📈", layout="wide")

# Initialize Supabase client
@st.cache_resource
def init_supabase():
    """Initialize Supabase client"""
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    
    if not supabase_url or not supabase_key:
        st.error("⚠️ Supabase credentials not found! Please set SUPABASE_URL and SUPABASE_KEY in your .env file.")
        st.stop()
    
    return create_client(supabase_url, supabase_key)

# Initialize session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'supabase' not in st.session_state:
    try:
        st.session_state.supabase = init_supabase()
    except Exception as e:
        st.error(f"Error connecting to Supabase: {e}")
        st.stop()

supabase: Client = st.session_state.supabase

# Authentication Functions
def sign_up(email, password):
    """Sign up a new user"""
    try:
        response = supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        if response.user:
            return True, "Account created successfully! Please check your email to verify your account."
        return False, "Failed to create account"
    except Exception as e:
        return False, str(e)

def sign_in(email, password):
    """Sign in an existing user"""
    try:
        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        if response.user:
            st.session_state.authenticated = True
            st.session_state.user = response.user
            return True, "Signed in successfully!"
        return False, "Invalid credentials"
    except Exception as e:
        return False, str(e)

def sign_out():
    """Sign out the current user"""
    try:
        supabase.auth.sign_out()
        st.session_state.authenticated = False
        st.session_state.user = None
        return True
    except Exception as e:
        return False

def check_auth():
    """Check if user is authenticated"""
    try:
        user = supabase.auth.get_user()
        if user.user:
            st.session_state.authenticated = True
            st.session_state.user = user.user
            return True
    except:
        pass
    return False

# Check authentication status
if not st.session_state.authenticated:
    check_auth()

# Database Functions (User-specific)
def add_holding_to_db(user_id, symbol, quantity, purchase_price, market_type, purchase_date=None, notes=None):
    """Add a holding to the database for a specific user"""
    try:
        data = {
            'user_id': user_id,
            'symbol': symbol.upper(),
            'quantity': float(quantity),
            'purchase_price': float(purchase_price),
            'market_type': market_type.lower(),
            'purchase_date': purchase_date or datetime.now().strftime('%Y-%m-%d'),
            'notes': notes
        }
        result = supabase.table('holdings').insert(data).execute()
        return True, result.data[0]['id'] if result.data else None
    except Exception as e:
        return False, str(e)

def get_all_holdings(user_id):
    """Get all holdings for a specific user"""
    try:
        result = supabase.table('holdings').select('*').eq('user_id', user_id).order('created_at', desc=True).execute()
        holdings = []
        for row in result.data:
            holdings.append({
                'id': row['id'],
                'symbol': row['symbol'],
                'quantity': row['quantity'],
                'purchase_price': row['purchase_price'],
                'market_type': row['market_type'],
                'purchase_date': row.get('purchase_date'),
                'notes': row.get('notes'),
                'created_at': row.get('created_at'),
                'total_cost': row['quantity'] * row['purchase_price']
            })
        return holdings
    except Exception as e:
        st.error(f"Error fetching holdings: {e}")
        return []

def remove_holding_from_db(holding_id, user_id):
    """Remove a holding from the database"""
    try:
        result = supabase.table('holdings').delete().eq('id', holding_id).eq('user_id', user_id).execute()
        return len(result.data) > 0
    except Exception as e:
        return False

# Market Data Functions
def get_market_data(symbol, market_type):
    """Fetch data for stocks or cryptocurrencies"""
    try:
        if market_type == 'crypto':
            if '-' not in symbol:
                symbol = f"{symbol}-USD"
            ticker = yf.Ticker(symbol)
        else:
            ticker = yf.Ticker(symbol)
        
        data = ticker.history(period="1d")
        
        if data.empty:
            return None
            
        current_price = data['Close'].iloc[-1]
        open_price = data['Open'].iloc[-1]
        change = current_price - open_price
        pct_change = (change / open_price) * 100
        
        info = ticker.info
        name = info.get('longName') or info.get('shortName') or symbol
        
        high_24h = data['High'].max() if len(data) > 0 else None
        low_24h = data['Low'].min() if len(data) > 0 else None
        
        return {
            "price": current_price,
            "change": pct_change,
            "name": name,
            "high_24h": high_24h,
            "low_24h": low_24h,
            "volume": data['Volume'].iloc[-1] if 'Volume' in data.columns else None
        }
    except Exception as e:
        st.error(f"Error fetching {symbol}: {e}")
        return None

def calculate_portfolio_value(user_id):
    """Calculate current portfolio value and metrics for a user"""
    holdings = get_all_holdings(user_id)
    
    if not holdings:
        return None
    
    total_cost = sum(holding['total_cost'] for holding in holdings)
    total_current_value = 0
    holdings_data = []
    
    for holding in holdings:
        symbol = holding['symbol']
        market_type = holding['market_type']
        
        if market_type == 'crypto' and '-' not in symbol:
            ticker_symbol = f"{symbol}-USD"
        else:
            ticker_symbol = symbol
        
        try:
            ticker = yf.Ticker(ticker_symbol)
            data = ticker.history(period="1d")
            
            if not data.empty:
                current_price = data['Close'].iloc[-1]
                current_value = holding['quantity'] * current_price
                total_current_value += current_value
                
                profit_loss = current_value - holding['total_cost']
                profit_loss_pct = (profit_loss / holding['total_cost']) * 100
                
                info = ticker.info
                name = info.get('longName') or info.get('shortName') or symbol
                
                holdings_data.append({
                    'id': holding['id'],
                    'symbol': symbol,
                    'name': name,
                    'quantity': holding['quantity'],
                    'purchase_price': holding['purchase_price'],
                    'current_price': current_price,
                    'total_cost': holding['total_cost'],
                    'current_value': current_value,
                    'profit_loss': profit_loss,
                    'profit_loss_pct': profit_loss_pct,
                    'market_type': market_type,
                    'purchase_date': holding.get('purchase_date'),
                    'notes': holding.get('notes')
                })
        except Exception as e:
            st.warning(f"Could not fetch data for {symbol}: {e}")
            continue
    
    total_profit_loss = total_current_value - total_cost
    total_profit_loss_pct = (total_profit_loss / total_cost * 100) if total_cost > 0 else 0
    
    return {
        'total_cost': total_cost,
        'total_current_value': total_current_value,
        'total_profit_loss': total_profit_loss,
        'total_profit_loss_pct': total_profit_loss_pct,
        'holdings': holdings_data
    }

# Main App
st.title("📈 CryptoPulse: Stock & Crypto Tracker")

# Authentication UI
if not st.session_state.authenticated:
    st.info("🔐 Please sign in or create an account to access your portfolio")
    
    tab_auth1, tab_auth2 = st.tabs(["🔑 Sign In", "📝 Sign Up"])
    
    with tab_auth1:
        st.header("Sign In")
        with st.form("sign_in_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Sign In", type="primary")
            
            if submit:
                if email and password:
                    success, message = sign_in(email, password)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please enter both email and password")
    
    with tab_auth2:
        st.header("Sign Up")
        with st.form("sign_up_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            password_confirm = st.text_input("Confirm Password", type="password")
            submit = st.form_submit_button("Sign Up", type="primary")
            
            if submit:
                if email and password:
                    if password == password_confirm:
                        success, message = sign_up(email, password)
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                    else:
                        st.error("Passwords do not match")
                else:
                    st.error("Please fill in all fields")
    
    # Market Tracker (available without login)
    st.divider()
    st.header("🔍 Market Tracker (Public)")
    
    with st.sidebar:
        st.title("⚙️ Market Settings")
        market_type = st.radio(
            "Select Market Type",
            ["Stock", "Crypto"],
            help="Choose between stock market or cryptocurrency market"
        )
        
        if market_type == "Stock":
            user_symbol = st.text_input(
                "Enter Stock Ticker", 
                value="AAPL",
                help="Examples: AAPL, NVDA, MSFT, GOOGL"
            ).upper()
            refresh_button = st.button("📊 Fetch Stock Data")
        else:
            user_symbol = st.text_input(
                "Enter Crypto Symbol", 
                value="BTC",
                help="Examples: BTC, ETH, SOL, DOGE (or BTC-USD, ETH-USD)"
            ).upper()
            refresh_button = st.button("₿ Fetch Crypto Data")
    
    if refresh_button:
        result = get_market_data(user_symbol, market_type.lower())
        
        if result:
            market_emoji = "₿" if market_type == "Crypto" else "📊"
            st.subheader(f"{market_emoji} {result['name']} ({user_symbol})")
            
            col1, col2 = st.columns(2)
            with col1:
                price_value = f"${result['price']:.2f}" if market_type == "Stock" else f"${result['price']:,.2f}"
                st.metric(label="Current Price", value=price_value)
            
            with col2:
                st.metric(
                    label="24h Change", 
                    value=f"{result['change']:.2f}%", 
                    delta=f"{result['change']:.2f}%"
                )
            
            if market_type == "Crypto" and result['high_24h'] and result['low_24h']:
                st.divider()
                st.subheader("24h Statistics")
                col3, col4, col5 = st.columns(3)
                with col3:
                    st.metric("24h High", f"${result['high_24h']:,.2f}")
                with col4:
                    st.metric("24h Low", f"${result['low_24h']:,.2f}")
                with col5:
                    if result['volume']:
                        vol_billions = result['volume'] / 1e9
                        st.metric("24h Volume", f"${vol_billions:.2f}B")
            
            st.success(f"✅ Live data for {user_symbol} fetched successfully!")
        else:
            st.warning(f"❌ Could not find {user_symbol}. Please check the symbol and try again.")

else:
    # User is authenticated - show full app
    user_email = st.session_state.user.email if st.session_state.user else "User"
    
    # Logout button
    col_header1, col_header2 = st.columns([3, 1])
    with col_header1:
        st.write(f"👋 Welcome, **{user_email}**")
    with col_header2:
        if st.button("🚪 Sign Out", type="secondary"):
            sign_out()
            st.rerun()
    
    # Main tabs
    tab1, tab2 = st.tabs(["🔍 Market Tracker", "💼 Portfolio Tracker"])
    
    # TAB 1: Market Tracker
    with tab1:
        st.header("Market Data Lookup")
        
        with st.sidebar:
            st.title("⚙️ Market Settings")
            market_type = st.radio(
                "Select Market Type",
                ["Stock", "Crypto"],
                help="Choose between stock market or cryptocurrency market"
            )
            
            if market_type == "Stock":
                user_symbol = st.text_input(
                    "Enter Stock Ticker", 
                    value="AAPL",
                    help="Examples: AAPL, NVDA, MSFT, GOOGL"
                ).upper()
                refresh_button = st.button("📊 Fetch Stock Data")
            else:
                user_symbol = st.text_input(
                    "Enter Crypto Symbol", 
                    value="BTC",
                    help="Examples: BTC, ETH, SOL, DOGE (or BTC-USD, ETH-USD)"
                ).upper()
                refresh_button = st.button("₿ Fetch Crypto Data")
        
        if refresh_button:
            result = get_market_data(user_symbol, market_type.lower())
            
            if result:
                market_emoji = "₿" if market_type == "Crypto" else "📊"
                st.subheader(f"{market_emoji} {result['name']} ({user_symbol})")
                
                col1, col2 = st.columns(2)
                with col1:
                    price_value = f"${result['price']:.2f}" if market_type == "Stock" else f"${result['price']:,.2f}"
                    st.metric(label="Current Price", value=price_value)
                
                with col2:
                    st.metric(
                        label="24h Change", 
                        value=f"{result['change']:.2f}%", 
                        delta=f"{result['change']:.2f}%"
                    )
                
                if market_type == "Crypto" and result['high_24h'] and result['low_24h']:
                    st.divider()
                    st.subheader("24h Statistics")
                    col3, col4, col5 = st.columns(3)
                    with col3:
                        st.metric("24h High", f"${result['high_24h']:,.2f}")
                    with col4:
                        st.metric("24h Low", f"${result['low_24h']:,.2f}")
                    with col5:
                        if result['volume']:
                            vol_billions = result['volume'] / 1e9
                            st.metric("24h Volume", f"${vol_billions:.2f}B")
                
                st.success(f"✅ Live data for {user_symbol} fetched successfully!")
            else:
                st.warning(f"❌ Could not find {user_symbol}. Please check the symbol and try again.")
        else:
            st.info("👆 Select a market type in the sidebar, enter a symbol, and click 'Fetch' to begin.")
    
    # TAB 2: Portfolio Tracker
    with tab2:
        st.header("💼 My Portfolio")
        user_id = st.session_state.user.id
        
        # Add New Holding
        with st.expander("➕ Add New Holding", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                portfolio_market_type = st.radio(
                    "Asset Type",
                    ["Stock", "Crypto"],
                    key="portfolio_market_type"
                )
                portfolio_symbol = st.text_input(
                    "Symbol",
                    placeholder="AAPL or BTC",
                    key="portfolio_symbol"
                ).upper()
                portfolio_purchase_date = st.date_input(
                    "Purchase Date",
                    value=datetime.now().date(),
                    key="portfolio_purchase_date"
                )
            
            with col2:
                portfolio_quantity = st.number_input(
                    "Quantity",
                    min_value=0.0,
                    value=1.0,
                    step=0.01,
                    key="portfolio_quantity"
                )
                portfolio_purchase_price = st.number_input(
                    "Purchase Price ($)",
                    min_value=0.0,
                    value=100.0,
                    step=0.01,
                    key="portfolio_purchase_price"
                )
                portfolio_notes = st.text_input(
                    "Notes (Optional)",
                    placeholder="e.g., Bought during dip",
                    key="portfolio_notes"
                )
            
            if st.button("Add to Portfolio", type="primary"):
                if portfolio_symbol:
                    success, result = add_holding_to_db(
                        user_id,
                        portfolio_symbol,
                        portfolio_quantity,
                        portfolio_purchase_price,
                        portfolio_market_type,
                        portfolio_purchase_date.strftime('%Y-%m-%d'),
                        portfolio_notes if portfolio_notes else None
                    )
                    if success:
                        st.success(f"✅ Added {portfolio_quantity} {portfolio_symbol} to portfolio!")
                        st.rerun()
                    else:
                        st.error(f"❌ Error adding holding: {result}")
                else:
                    st.error("Please enter a symbol")
        
        # Calculate and display portfolio
        portfolio_data = calculate_portfolio_value(user_id)
        
        if portfolio_data and portfolio_data['holdings']:
            # Portfolio Summary
            st.divider()
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Invested", f"${portfolio_data['total_cost']:,.2f}")
            with col2:
                st.metric("Current Value", f"${portfolio_data['total_current_value']:,.2f}")
            with col3:
                st.metric(
                    "Total P&L",
                    f"${portfolio_data['total_profit_loss']:,.2f}",
                    delta=f"{portfolio_data['total_profit_loss_pct']:.2f}%"
                )
            with col4:
                roi_emoji = "🟢" if portfolio_data['total_profit_loss_pct'] >= 0 else "🔴"
                st.metric("ROI", f"{roi_emoji} {portfolio_data['total_profit_loss_pct']:.2f}%")
            
            # Portfolio Allocation Chart
            st.divider()
            st.subheader("📊 Portfolio Allocation")
            
            allocation_df = pd.DataFrame([
                {
                    'Symbol': h['symbol'],
                    'Value': h['current_value'],
                    'Percentage': (h['current_value'] / portfolio_data['total_current_value']) * 100
                }
                for h in portfolio_data['holdings']
            ])
            
            fig = px.pie(allocation_df, values='Value', names='Symbol', title="Portfolio Distribution by Value")
            st.plotly_chart(fig, use_container_width=True)
            
            # Holdings Table
            st.divider()
            st.subheader("📋 Holdings Details")
            
            holdings_df = pd.DataFrame(portfolio_data['holdings'])
            holdings_df = holdings_df[[
                'symbol', 'name', 'quantity', 'purchase_price', 'purchase_date',
                'current_price', 'current_value', 'profit_loss', 'profit_loss_pct', 'notes'
            ]]
            holdings_df.columns = [
                'Symbol', 'Name', 'Quantity', 'Purchase Price', 'Purchase Date',
                'Current Price', 'Current Value', 'P&L', 'P&L %', 'Notes'
            ]
            
            display_df = holdings_df.copy()
            display_df['Purchase Price'] = display_df['Purchase Price'].apply(lambda x: f"${x:,.2f}")
            display_df['Current Price'] = display_df['Current Price'].apply(lambda x: f"${x:,.2f}")
            display_df['Current Value'] = display_df['Current Value'].apply(lambda x: f"${x:,.2f}")
            display_df['P&L'] = display_df['P&L'].apply(lambda x: f"${x:,.2f}")
            display_df['P&L %'] = display_df['P&L %'].apply(lambda x: f"{x:.2f}%")
            display_df['Notes'] = display_df['Notes'].fillna('')
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            # Remove Holdings
            st.divider()
            st.subheader("🗑️ Manage Holdings")
            
            holding_options = [
                f"{h['symbol']} - {h['quantity']} @ ${h['purchase_price']:.2f}"
                for h in portfolio_data['holdings']
            ]
            
            selected_holding = st.selectbox(
                "Select holding to remove",
                range(len(holding_options)),
                format_func=lambda x: holding_options[x]
            )
            
            if st.button("🗑️ Remove Selected Holding", type="secondary"):
                holding_id = portfolio_data['holdings'][selected_holding]['id']
                if remove_holding_from_db(holding_id, user_id):
                    st.success("✅ Holding removed!")
                    st.rerun()
                else:
                    st.error("❌ Failed to remove holding")
        else:
            st.info("👆 Your portfolio is empty. Add holdings using the 'Add New Holding' section above.")
