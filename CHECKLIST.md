# Pre-Flight Checklist

Complete this checklist before running the pipeline for the first time.

## ☑️ System Requirements

- [ ] Python 3.8 or higher installed
  ```bash
  python --version
  ```

- [ ] PostgreSQL 13+ installed and running
  ```bash
  # Windows: Check services or run
  psql --version
  ```

- [ ] pip package manager available
  ```bash
  pip --version
  ```

- [ ] Git installed (for version control)
  ```bash
  git --version
  ```

---

## ☑️ Environment Setup

- [ ] Virtual environment created
  ```bash
  python -m venv venv
  ```

- [ ] Virtual environment activated
  ```bash
  venv\Scripts\activate  # Windows
  # source venv/bin/activate  # Mac/Linux
  ```

- [ ] All dependencies installed
  ```bash
  pip install -r requirements.txt
  ```

- [ ] No import errors when testing
  ```bash
  python -c "import requests, pandas, sqlalchemy"
  ```

---

## ☑️ Database Configuration

- [ ] PostgreSQL service is running
  - Windows: Services → postgresql-x64-13
  - Or command: `net start postgresql-x64-13`

- [ ] Database `market_tracker` created
  ```sql
  -- Connect with psql and run:
  CREATE DATABASE market_tracker;
  ```

- [ ] Database connection tested
  ```bash
  psql -U postgres -d market_tracker -c "SELECT 1"
  ```

- [ ] Schema initialized
  ```bash
  python -c "from src.load import init_db; init_db()"
  ```

- [ ] Table `asset_prices` exists
  ```sql
  \dt  -- in psql
  ```

---

## ☑️ Configuration File

- [ ] `.env` file created from `.env.example`
  ```bash
  copy .env.example .env
  ```

- [ ] Database credentials configured
  ```ini
  DB_HOST=localhost
  DB_PORT=5432
  DB_NAME=market_tracker
  DB_USER=postgres
  DB_PASSWORD=YOUR_ACTUAL_PASSWORD  ← UPDATE THIS
  ```

- [ ] Assets to track specified
  ```ini
  ASSETS_TO_TRACK=bitcoin,ethereum,solana
  ```

- [ ] Threshold configured (optional)
  ```ini
  PRICE_DROP_THRESHOLD=5.0
  ```

- [ ] SMTP settings configured (optional, for alerts)
  ```ini
  SMTP_USERNAME=your_email@gmail.com  ← UPDATE
  SMTP_PASSWORD=your_app_password      ← UPDATE
  ALERT_EMAIL_TO=recipient@email.com   ← UPDATE
  ```

---

## ☑️ Component Testing

Test each component individually before running the full pipeline:

- [ ] Configuration loading works
  ```bash
  python -c "from src.utils.config import Config; Config.print_config()"
  ```

- [ ] Logging system works
  ```bash
  python -c "from src.utils.logger import setup_logger; logger = setup_logger(); logger.info('Test')"
  ```

- [ ] Database connection works
  ```bash
  python -c "from src.load import DatabaseLoader; db = DatabaseLoader(); print('Connected!' if db.test_connection() else 'Failed')"
  ```

- [ ] API extraction works (requires internet)
  ```bash
  python src/extract.py
  ```
  Expected: Prints price data for bitcoin, ethereum, solana

- [ ] Data transformation works
  ```bash
  python src/transform.py
  ```
  Expected: Prints transformed data summary

- [ ] Database operations work
  ```bash
  python src/load.py
  ```
  Expected: Inserts test record and retrieves it

---

## ☑️ Directory Structure

- [ ] Required directories exist
  ```
  data/raw/
  data/processed/
  logs/
  sql/
  src/utils/
  tests/
  ```

- [ ] Write permissions verified
  ```bash
  # Try creating a test file
  echo test > logs\test.txt
  del logs\test.txt
  ```

---

## ☑️ Network & API Access

- [ ] Internet connection available
  ```bash
  ping google.com
  ```

- [ ] CoinGecko API accessible
  ```bash
  curl https://api.coingecko.com/api/v3/ping
  ```

- [ ] Firewall allows Python network access

- [ ] No proxy issues (if behind corporate proxy)

---

## ☑️ Email Alerts (Optional)

Only if you want email notifications:

- [ ] SMTP server reachable
  ```bash
  # Test with telnet (if available)
  telnet smtp.gmail.com 587
  ```

- [ ] Gmail App Password created (if using Gmail)
  1. Enable 2-Factor Authentication
  2. Generate App Password at: https://myaccount.google.com/apppasswords

- [ ] Test email can be sent
  ```bash
  python src/alerts.py
  ```

---

## ☑️ Final Validation

- [ ] All imports work
  ```bash
  python -c "from src import extract, transform, load, alerts"
  ```

- [ ] Config validation passes
  ```bash
  python -c "from src.utils.config import Config; Config.validate_config()"
  ```

- [ ] Main script runs without errors
  ```bash
  python main.py
  ```

- [ ] Data appears in database
  ```sql
  SELECT * FROM asset_prices ORDER BY timestamp DESC LIMIT 5;
  ```

- [ ] Log files created
  ```bash
  dir logs\
  ```

---

## ☑️ Post-Run Verification

After running the pipeline successfully:

- [ ] No error messages in console output

- [ ] Log file shows "SUCCESS" status
  ```
  Status: SUCCESS ✓
  ```

- [ ] Records exist in database
  ```sql
  SELECT COUNT(*) FROM asset_prices;
  ```

- [ ] Latest prices match current market prices (approximately)
  ```sql
  SELECT asset_name, price, timestamp 
  FROM asset_prices 
  ORDER BY timestamp DESC 
  LIMIT 3;
  ```

- [ ] Timestamps are in UTC

- [ ] No threshold breaches (unless prices actually dropped)
  ```sql
  SELECT * FROM asset_prices WHERE threshold_met = TRUE;
  ```

---

## 🚨 Common Issues & Solutions

### Issue: "ModuleNotFoundError"
**Solution:** 
```bash
# Make sure venv is activated
venv\Scripts\activate
pip install -r requirements.txt
```

### Issue: "Database connection failed"
**Solution:**
```bash
# Check PostgreSQL is running
net start postgresql-x64-13

# Verify credentials in .env
# Try connecting manually
psql -U postgres
```

### Issue: "API rate limit exceeded"
**Solution:**
```bash
# Wait a few minutes between runs
# Or get a CoinGecko API key
# Reduce number of tracked assets
```

### Issue: "Permission denied" on logs/
**Solution:**
```bash
# Run as administrator or
# Check folder permissions
icacls logs /grant Users:F
```

### Issue: Email alerts not working
**Solution:**
```bash
# For Gmail: Use App Password, not regular password
# Check SMTP settings are correct
# Verify firewall allows port 587
```

---

## ✅ Ready to Deploy!

Once all checkboxes are complete:

1. Your pipeline is ready for production use
2. You can schedule it to run automatically
3. It's ready to showcase in your portfolio

---

## 📝 Notes

- Keep your `.env` file secure and never commit it to Git
- Regularly check logs for errors
- Monitor database size growth
- Consider adding data retention policies
- Back up your database periodically

---

**Last Updated:** 2026-01-13

**Status:** [ ] Not Started  [✓] Complete
