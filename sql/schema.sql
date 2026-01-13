-- Database Schema for Automated Market Tracker
-- PostgreSQL 13+

-- Drop table if exists (use with caution in production)
DROP TABLE IF EXISTS asset_prices CASCADE;

-- Main table for storing asset price data
CREATE TABLE asset_prices (
    id SERIAL PRIMARY KEY,
    asset_id VARCHAR(50) NOT NULL,
    asset_name VARCHAR(100),
    asset_symbol VARCHAR(10),
    price DECIMAL(18, 8) NOT NULL,
    volume_24h DECIMAL(18, 2),
    market_cap DECIMAL(20, 2),
    price_change_24h DECIMAL(10, 4),
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    threshold_met BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Ensure no duplicate entries for the same asset at the same time
    UNIQUE(asset_id, timestamp)
);

-- Indexes for optimizing common queries
CREATE INDEX idx_asset_timestamp ON asset_prices(asset_id, timestamp DESC);
CREATE INDEX idx_threshold_met ON asset_prices(threshold_met) WHERE threshold_met = TRUE;
CREATE INDEX idx_created_at ON asset_prices(created_at DESC);
CREATE INDEX idx_asset_id ON asset_prices(asset_id);

-- Comments for documentation
COMMENT ON TABLE asset_prices IS 'Stores historical price data for tracked financial assets';
COMMENT ON COLUMN asset_prices.asset_id IS 'Unique identifier for the asset (e.g., bitcoin, ethereum)';
COMMENT ON COLUMN asset_prices.asset_name IS 'Human-readable name of the asset';
COMMENT ON COLUMN asset_prices.price IS 'Current price in USD';
COMMENT ON COLUMN asset_prices.volume_24h IS '24-hour trading volume in USD';
COMMENT ON COLUMN asset_prices.market_cap IS 'Total market capitalization in USD';
COMMENT ON COLUMN asset_prices.threshold_met IS 'Flag indicating if price drop threshold was exceeded';
COMMENT ON COLUMN asset_prices.timestamp IS 'Time when the price was recorded (UTC)';
COMMENT ON COLUMN asset_prices.created_at IS 'Time when the record was inserted into database (UTC)';

-- View for recent price movements
CREATE OR REPLACE VIEW recent_price_movements AS
SELECT 
    asset_id,
    asset_name,
    asset_symbol,
    price,
    price_change_24h,
    volume_24h,
    timestamp,
    threshold_met
FROM asset_prices
WHERE timestamp >= NOW() - INTERVAL '7 days'
ORDER BY timestamp DESC;

-- View for assets with significant price drops
CREATE OR REPLACE VIEW significant_price_drops AS
SELECT 
    asset_id,
    asset_name,
    price,
    price_change_24h,
    timestamp,
    LAG(price, 1) OVER (PARTITION BY asset_id ORDER BY timestamp) as previous_price,
    ((price - LAG(price, 1) OVER (PARTITION BY asset_id ORDER BY timestamp)) 
        / LAG(price, 1) OVER (PARTITION BY asset_id ORDER BY timestamp)) * 100 as price_change_pct
FROM asset_prices
WHERE threshold_met = TRUE
ORDER BY timestamp DESC;

-- Function to calculate hourly price change percentage
CREATE OR REPLACE FUNCTION get_hourly_price_change(
    p_asset_id VARCHAR,
    p_hours INTEGER DEFAULT 1
)
RETURNS TABLE (
    asset_id VARCHAR,
    current_price DECIMAL,
    previous_price DECIMAL,
    price_change_pct DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    WITH latest AS (
        SELECT ap.price
        FROM asset_prices ap
        WHERE ap.asset_id = p_asset_id
        ORDER BY ap.timestamp DESC
        LIMIT 1
    ),
    previous AS (
        SELECT ap.price
        FROM asset_prices ap
        WHERE ap.asset_id = p_asset_id
        AND ap.timestamp <= NOW() - (p_hours || ' hours')::INTERVAL
        ORDER BY ap.timestamp DESC
        LIMIT 1
    )
    SELECT 
        p_asset_id,
        latest.price,
        previous.price,
        CASE 
            WHEN previous.price > 0 THEN
                ((latest.price - previous.price) / previous.price) * 100
            ELSE NULL
        END as price_change_pct
    FROM latest, previous;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions (adjust user as needed)
-- GRANT SELECT, INSERT, UPDATE ON asset_prices TO market_tracker_user;
-- GRANT USAGE, SELECT ON SEQUENCE asset_prices_id_seq TO market_tracker_user;
