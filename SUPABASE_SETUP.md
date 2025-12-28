# Supabase Setup Guide

This guide will help you set up Supabase for CryptoPulse with user authentication and database storage.

## Step 1: Create a Supabase Account

1. Go to [https://supabase.com](https://supabase.com)
2. Click "Start your project" and sign up (it's free!)
3. Create a new project:
   - Choose an organization (or create one)
   - Project name: `crypto-pulse` (or any name you like)
   - Database password: Choose a strong password (save it!) MunchieIsFat#1
   - Region: Choose closest to you
   - Click "Create new project"

## Step 2: Get Your Supabase Credentials

1. In your Supabase project dashboard, go to **Settings** → **API**
2. You'll see:
   - **Project URL** (copy this) 
   - **anon/public key** (copy this - it's safe to use in frontend)

## Step 3: Create the Database Table

1. In Supabase dashboard, go to **SQL Editor**
2. Click "New query"
3. Copy and paste the SQL from `supabase_schema.sql` (or see below)
4. Click "Run" to execute

### SQL Schema:

```sql
-- Create holdings table
CREATE TABLE IF NOT EXISTS holdings (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    symbol TEXT NOT NULL,
    quantity DECIMAL(18, 8) NOT NULL,
    purchase_price DECIMAL(18, 2) NOT NULL,
    market_type TEXT NOT NULL CHECK (market_type IN ('stock', 'crypto')),
    purchase_date DATE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS idx_holdings_user_id ON holdings(user_id);
CREATE INDEX IF NOT EXISTS idx_holdings_symbol ON holdings(symbol);

-- Enable Row Level Security (RLS)
ALTER TABLE holdings ENABLE ROW LEVEL SECURITY;

-- Create policy: Users can only see their own holdings
CREATE POLICY "Users can view own holdings"
    ON holdings FOR SELECT
    USING (auth.uid() = user_id);

-- Create policy: Users can insert their own holdings
CREATE POLICY "Users can insert own holdings"
    ON holdings FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- Create policy: Users can update their own holdings
CREATE POLICY "Users can update own holdings"
    ON holdings FOR UPDATE
    USING (auth.uid() = user_id);

-- Create policy: Users can delete their own holdings
CREATE POLICY "Users can delete own holdings"
    ON holdings FOR DELETE
    USING (auth.uid() = user_id);
```

## Step 4: Configure Environment Variables

1. Create a `.env` file in your project root (if it doesn't exist)
2. Add your Supabase credentials:

```env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key-here
```

3. **Important**: Never commit your `.env` file to git! It's already in `.gitignore`

## Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 6: Run the App

```bash
streamlit run app.py
```

## Features

✅ **User Authentication**: Sign up, sign in, sign out
✅ **User-Specific Data**: Each user has their own portfolio
✅ **Persistent Storage**: Data stored in cloud PostgreSQL database
✅ **Row Level Security**: Users can only access their own data
✅ **Email Verification**: Supabase handles email verification

## Troubleshooting

### "Supabase credentials not found"
- Make sure you created a `.env` file
- Check that `SUPABASE_URL` and `SUPABASE_KEY` are set correctly
- Restart Streamlit after creating/updating `.env`

### "Error connecting to Supabase"
- Verify your Supabase URL and key are correct
- Check your internet connection
- Make sure your Supabase project is active

### "Table does not exist"
- Run the SQL schema in Supabase SQL Editor
- Check that the table was created successfully

### Authentication issues
- Make sure email verification is enabled in Supabase (Settings → Auth)
- Check your email spam folder for verification emails
- Try resetting your password if needed

## Security Notes

- The `anon` key is safe to use in frontend applications
- Row Level Security (RLS) ensures users can only access their own data
- Never share your `service_role` key (only use `anon` key)

