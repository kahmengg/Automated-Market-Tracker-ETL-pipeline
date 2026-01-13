-- Common analytical queries for the Automated Market Tracker

-- 1. Get latest price for all tracked assets
SELECT 
    asset_id,
    asset_name,
    asset_symbol,
    price,
    volume_24h,
    market_cap,
    timestamp
FROM asset_prices ap1
WHERE timestamp = (
    SELECT MAX(timestamp)
    FROM asset_prices ap2
    WHERE ap2.asset_id = ap1.asset_id
)
ORDER BY market_cap DESC NULLS LAST;

-- 2. Calculate 24-hour price change for each asset
SELECT 
    a.asset_id,
    a.asset_name,
    a.price as current_price,
    b.price as price_24h_ago,
    ((a.price - b.price) / b.price) * 100 as price_change_pct,
    a.volume_24h
FROM asset_prices a
INNER JOIN asset_prices b ON a.asset_id = b.asset_id
WHERE a.timestamp >= NOW() - INTERVAL '1 hour'
AND b.timestamp >= NOW() - INTERVAL '25 hours'
AND b.timestamp <= NOW() - INTERVAL '23 hours'
ORDER BY price_change_pct DESC;

-- 3. Find assets with highest volatility (price variance)
SELECT 
    asset_id,
    asset_name,
    COUNT(*) as data_points,
    AVG(price) as avg_price,
    STDDEV(price) as price_stddev,
    (STDDEV(price) / AVG(price)) * 100 as coefficient_of_variation
FROM asset_prices
WHERE timestamp >= NOW() - INTERVAL '7 days'
GROUP BY asset_id, asset_name
HAVING COUNT(*) > 10
ORDER BY coefficient_of_variation DESC;

-- 4. Get hourly average prices for the last 24 hours
SELECT 
    asset_id,
    asset_name,
    DATE_TRUNC('hour', timestamp) as hour,
    AVG(price) as avg_price,
    MIN(price) as min_price,
    MAX(price) as max_price,
    SUM(volume_24h) as total_volume
FROM asset_prices
WHERE timestamp >= NOW() - INTERVAL '24 hours'
GROUP BY asset_id, asset_name, DATE_TRUNC('hour', timestamp)
ORDER BY hour DESC, asset_id;

-- 5. Identify all threshold breaches
SELECT 
    asset_id,
    asset_name,
    price,
    timestamp,
    price_change_24h
FROM asset_prices
WHERE threshold_met = TRUE
ORDER BY timestamp DESC
LIMIT 50;

-- 6. Get data quality metrics
SELECT 
    asset_id,
    COUNT(*) as total_records,
    COUNT(DISTINCT DATE(timestamp)) as days_tracked,
    MIN(timestamp) as first_record,
    MAX(timestamp) as last_record,
    MAX(timestamp) - MIN(timestamp) as tracking_duration
FROM asset_prices
GROUP BY asset_id
ORDER BY total_records DESC;
