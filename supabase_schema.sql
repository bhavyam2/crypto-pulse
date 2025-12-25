-- CryptoPulse Database Schema for Supabase
-- Run this in Supabase SQL Editor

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

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_holdings_user_id ON holdings(user_id);
CREATE INDEX IF NOT EXISTS idx_holdings_symbol ON holdings(symbol);
CREATE INDEX IF NOT EXISTS idx_holdings_created_at ON holdings(created_at DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE holdings ENABLE ROW LEVEL SECURITY;

-- Drop existing policies if they exist (for re-running this script)
DROP POLICY IF EXISTS "Users can view own holdings" ON holdings;
DROP POLICY IF EXISTS "Users can insert own holdings" ON holdings;
DROP POLICY IF EXISTS "Users can update own holdings" ON holdings;
DROP POLICY IF EXISTS "Users can delete own holdings" ON holdings;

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

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
DROP TRIGGER IF EXISTS update_holdings_updated_at ON holdings;
CREATE TRIGGER update_holdings_updated_at
    BEFORE UPDATE ON holdings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

