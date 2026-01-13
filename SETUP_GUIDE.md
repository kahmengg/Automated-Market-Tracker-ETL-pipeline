# Automated Market Tracker - Setup Guide

## Quick Start

Follow these steps to get your ETL pipeline up and running:

### 1. Prerequisites

Ensure you have the following installed:
- **Python 3.8+**
- **PostgreSQL 13+** ([Download here](https://www.postgresql.org/download/))
- **pip** (Python package manager)

### 2. Clone and Navigate

```bash
cd c:\Users\ITKOKM\Downloads\build_something
```

### 3. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On Mac/Linux:
# source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Set Up PostgreSQL Database

#### Option A: Using pgAdmin or psql

```sql
-- Connect to PostgreSQL and create database
CREATE DATABASE market_tracker;

-- Create user (optional, for better security)
CREATE USER market_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE market_tracker TO market_user;
```

#### Option B: Using Command Line (psql)

```bash
# Connect to PostgreSQL
psql -U postgres

# Then run:
CREATE DATABASE market_tracker;
\q
```

### 6. Configure Environment Variables

```bash
# Copy the example environment file
copy .env.example .env

# Edit .env file with your actual credentials
# Use notepad, VS Code, or any text editor
notepad .env
```

**Required configurations in .env:**

```ini
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=market_tracker
DB_USER=postgres
DB_PASSWORD=YOUR_POSTGRES_PASSWORD_HERE

# API Keys (Optional - free tier works without keys)
COINGECKO_API_KEY=
ALPHA_VANTAGE_API_KEY=

# Alert Configuration (Optional - required only for email alerts)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
ALERT_EMAIL_TO=recipient@example.com

# Pipeline Configuration
PRICE_DROP_THRESHOLD=5.0
ASSETS_TO_TRACK=bitcoin,ethereum,solana

# Logging
LOG_LEVEL=INFO
```

**Note for Gmail users:**
- You need to use an [App Password](https://support.google.com/accounts/answer/185833?hl=en), not your regular Gmail password
- Enable 2-factor authentication first
- Generate an App Password from your Google Account settings

### 7. Initialize the Database

```bash
# Initialize database schema
python -c "from src.load import init_db; init_db()"
```

You should see output like:
```
Database engine initialized successfully
Database market_tracker already exists
Database schema initialized
✓ Database initialization completed successfully
```

### 8. Test Individual Components (Optional)

```bash
# Test data extraction
python src/extract.py

# Test data transformation
python src/transform.py

# Test database operations
python src/load.py

# Test alerts (requires SMTP config)
python src/alerts.py
```

### 9. Run the Complete Pipeline

```bash
python main.py
```

Expected output:
```
============================================================
STARTING MARKET TRACKER ETL PIPELINE
Execution Time: 2026-01-13 14:30:00 UTC
============================================================

============================================================
PIPELINE SETUP
============================================================
Validating configuration...
Configuration Loaded:
  Database Host: localhost
  Database Name: market_tracker
  Assets to Track: bitcoin, ethereum, solana
  Price Drop Threshold: 5.0%
  Log Level: INFO
...

============================================================
EXTRACTION PHASE
============================================================
Fetching prices for 3 assets: bitcoin, ethereum, solana
Successfully extracted 3 price records
...

✓ Pipeline execution completed successfully!
```

## Troubleshooting

### Database Connection Issues

**Error:** `could not connect to server`

**Solution:**
1. Make sure PostgreSQL is running:
   ```bash
   # Windows: Check Services (Win + R, type services.msc)
   # Look for "postgresql-x64-13" or similar
   
   # Or restart PostgreSQL service
   net start postgresql-x64-13
   ```

2. Verify credentials in `.env` file
3. Check if PostgreSQL is listening on port 5432:
   ```bash
   netstat -an | findstr 5432
   ```

### Import Errors

**Error:** `ModuleNotFoundError: No module named 'src'`

**Solution:**
Make sure you're running commands from the project root directory:
```bash
cd c:\Users\ITKOKM\Downloads\build_something
python main.py
```

### API Rate Limiting

**Error:** `429 Too Many Requests`

**Solution:**
- CoinGecko free tier allows 10-30 calls/minute
- Add delays between runs or get an API key
- Consider reducing the number of tracked assets

### Email Alert Issues

**Error:** `Authentication failed` or `SMTP error`

**Solution:**
1. For Gmail, use an App Password (not your regular password)
2. Enable "Less secure app access" or use OAuth2
3. Check firewall settings for port 587
4. Test with a simple email first

## Running on a Schedule

### Windows Task Scheduler

1. Open Task Scheduler (Win + R, type `taskschd.msc`)
2. Create Basic Task
3. Set trigger (e.g., Daily at 9 AM)
4. Action: Start a Program
   - Program: `C:\Users\ITKOKM\Downloads\build_something\venv\Scripts\python.exe`
   - Arguments: `main.py`
   - Start in: `C:\Users\ITKOKM\Downloads\build_something`

### Using Python Schedule Library

Create `scheduler.py`:

```python
import schedule
import time
from main import main

# Run every 15 minutes
schedule.every(15).minutes.do(main)

print("Scheduler started. Press Ctrl+C to stop.")
while True:
    schedule.run_pending()
    time.sleep(1)
```

Run it:
```bash
python scheduler.py
```

## Verification

### Check Database Contents

```bash
# Connect to database
psql -U postgres -d market_tracker

# View recent records
SELECT * FROM asset_prices ORDER BY timestamp DESC LIMIT 10;

# Check for threshold breaches
SELECT * FROM asset_prices WHERE threshold_met = TRUE;

# View latest prices
SELECT DISTINCT ON (asset_id) 
    asset_id, asset_name, price, timestamp 
FROM asset_prices 
ORDER BY asset_id, timestamp DESC;
```

### Check Logs

```bash
# View latest log file
type logs\pipeline_20260113.log

# Or use tail equivalent for Windows (PowerShell)
Get-Content logs\pipeline_20260113.log -Tail 50
```

## Next Steps

1. **Customize Asset List**: Edit `ASSETS_TO_TRACK` in `.env`
2. **Adjust Thresholds**: Modify `PRICE_DROP_THRESHOLD` for different alert sensitivity
3. **Add Visualizations**: Connect to Grafana or build a dashboard
4. **Scale Up**: Consider cloud deployment (AWS, Azure, GCP)
5. **Add More Sources**: Implement stock price extraction using Alpha Vantage

## Getting Help

- Check logs in `logs/` directory for detailed error messages
- Review `.env` configuration for typos
- Ensure all services (PostgreSQL) are running
- Verify network connectivity for API calls

## Success Criteria

You've successfully set up the pipeline when:
- ✓ Database connection test passes
- ✓ API extraction returns price data
- ✓ Data is stored in PostgreSQL
- ✓ Logs show "Pipeline execution completed successfully"
- ✓ You can query recent prices from the database

---

**Need help?** Check the logs or review individual module tests for more detailed debugging.
