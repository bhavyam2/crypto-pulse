# 📈 CryptoPulse: Stock & Crypto Tracker

A modern Streamlit application for tracking stocks and cryptocurrencies with user authentication and cloud-based portfolio management.

## Features

✅ **User Authentication** - Sign up, sign in, and secure account management  
✅ **Market Tracker** - Real-time stock and cryptocurrency price data  
✅ **Portfolio Tracker** - Track your investments with profit/loss calculations  
✅ **Cloud Database** - Persistent storage using Supabase (PostgreSQL)  
✅ **User-Specific Data** - Each user has their own private portfolio  
✅ **Interactive Charts** - Visual portfolio allocation with Plotly  
✅ **24/7 Access** - Data persists even when the app isn't running  

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Supabase

1. Create a free account at [supabase.com](https://supabase.com)
2. Create a new project
3. Get your credentials from Settings → API
4. Run the SQL schema from `supabase_schema.sql` in Supabase SQL Editor
5. See `SUPABASE_SETUP.md` for detailed instructions

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key-here
```

### 4. Run the App

```bash
streamlit run app.py
```

## Project Structure

```
crypto-pulse/
├── app.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (not in git)
├── .gitignore            # Git ignore rules
├── supabase_schema.sql    # Database schema for Supabase
├── SUPABASE_SETUP.md      # Detailed Supabase setup guide
└── README.md             # This file
```

## Technologies Used

- **Streamlit** - Web app framework
- **Supabase** - Backend (PostgreSQL + Authentication)
- **yfinance** - Market data API
- **Plotly** - Interactive charts
- **Pandas** - Data manipulation

## Security

- Row Level Security (RLS) ensures users can only access their own data
- Secure authentication handled by Supabase
- Environment variables for sensitive credentials
- Password hashing and email verification included

## License

MIT License - feel free to use and modify!
