# Quick Command Reference

## Setup Commands

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env

# Initialize database
python -c "from src.load import init_db; init_db()"
```

## Running the Pipeline

```bash
# Run complete pipeline
python main.py

# Test individual components
python src/extract.py    # Test API extraction
python src/transform.py  # Test data transformation
python src/load.py       # Test database operations
python src/alerts.py     # Test email alerts
```

## Database Commands

```bash
# Connect to database
psql -U postgres -d market_tracker

# Common queries
SELECT * FROM asset_prices ORDER BY timestamp DESC LIMIT 10;
SELECT * FROM asset_prices WHERE threshold_met = TRUE;
SELECT COUNT(*) FROM asset_prices;
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_transform.py -v

# Run with coverage
pytest tests/ -v --cov=src --cov-report=html
```

## Maintenance

```bash
# View logs (PowerShell)
Get-Content logs\pipeline_20260113.log -Tail 50

# Clear old data (be careful!)
# DELETE FROM asset_prices WHERE timestamp < NOW() - INTERVAL '30 days';

# Check database size
# SELECT pg_size_pretty(pg_database_size('market_tracker'));
```

## Environment Variables (Quick Reference)

| Variable | Description | Required |
|----------|-------------|----------|
| `DB_PASSWORD` | PostgreSQL password | ✓ Yes |
| `DB_HOST` | Database host | No (default: localhost) |
| `DB_NAME` | Database name | No (default: market_tracker) |
| `SMTP_USERNAME` | Email for alerts | Only for alerts |
| `SMTP_PASSWORD` | Email password | Only for alerts |
| `ASSETS_TO_TRACK` | Comma-separated asset list | No (default: bitcoin,ethereum) |
| `PRICE_DROP_THRESHOLD` | Alert threshold % | No (default: 5.0) |

## Typical Workflow

1. **Daily/Scheduled Run:**
   ```bash
   python main.py
   ```

2. **Check Results:**
   ```sql
   SELECT asset_name, price, timestamp 
   FROM asset_prices 
   ORDER BY timestamp DESC LIMIT 5;
   ```

3. **Monitor Breaches:**
   ```sql
   SELECT * FROM asset_prices 
   WHERE threshold_met = TRUE 
   AND timestamp >= NOW() - INTERVAL '24 hours';
   ```

## Troubleshooting Quick Fixes

| Issue | Quick Fix |
|-------|-----------|
| Database connection failed | Check PostgreSQL service is running |
| Import errors | Run from project root directory |
| API rate limit | Add delays or get API key |
| Email not sending | Use Gmail App Password |
| No data extracted | Check internet connection |

## File Locations

- **Logs:** `logs/pipeline_YYYYMMDD.log`
- **Raw Data:** `data/raw/raw_data_*.json`
- **Processed Data:** `data/processed/processed_data_*.csv`
- **Config:** `.env` (create from `.env.example`)

## Support Asset IDs (CoinGecko)

Common asset IDs you can track:
- `bitcoin`, `ethereum`, `solana`, `cardano`
- `binancecoin`, `ripple`, `dogecoin`
- `polkadot`, `avalanche-2`, `chainlink`

Find more: https://api.coingecko.com/api/v3/coins/list
