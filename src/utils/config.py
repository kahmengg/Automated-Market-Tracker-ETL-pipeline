"""
Configuration management for the ETL pipeline.
Loads environment variables and provides centralized config access.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class Config:
    """Configuration class for the ETL pipeline."""
    
    # Database Configuration
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 5432))
    DB_NAME = os.getenv('DB_NAME', 'market_tracker')
    DB_USER = os.getenv('DB_USER', 'postgres')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    
    @classmethod
    def get_db_connection_string(cls):
        """Returns PostgreSQL connection string."""
        return f"postgresql://{cls.DB_USER}:{cls.DB_PASSWORD}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
    
    # API Configuration
    COINGECKO_API_KEY = os.getenv('COINGECKO_API_KEY', '')
    ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY', '')
    
    # CoinGecko API Endpoints
    COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
    COINGECKO_PRICE_ENDPOINT = f"{COINGECKO_BASE_URL}/simple/price"
    
    # Alert Configuration
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    SMTP_USERNAME = os.getenv('SMTP_USERNAME', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    ALERT_EMAIL_TO = os.getenv('ALERT_EMAIL_TO', '')
    
    # Pipeline Configuration
    PRICE_DROP_THRESHOLD = float(os.getenv('PRICE_DROP_THRESHOLD', 5.0))
    CHECK_INTERVAL_MINUTES = int(os.getenv('CHECK_INTERVAL_MINUTES', 15))
    ASSETS_TO_TRACK = os.getenv('ASSETS_TO_TRACK', 'bitcoin,ethereum').split(',')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_DIR = Path(__file__).parent.parent.parent / 'logs'
    LOG_FILE = LOG_DIR / 'pipeline.log'
    
    # Data Directories
    DATA_DIR = Path(__file__).parent.parent.parent / 'data'
    RAW_DATA_DIR = DATA_DIR / 'raw'
    PROCESSED_DATA_DIR = DATA_DIR / 'processed'
    
    # Retry Configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds
    
    @classmethod
    def validate_config(cls):
        """Validates that required configuration values are set."""
        required_configs = {
            'DB_PASSWORD': cls.DB_PASSWORD,
            'SMTP_USERNAME': cls.SMTP_USERNAME,
            'SMTP_PASSWORD': cls.SMTP_PASSWORD,
        }
        
        missing = [key for key, value in required_configs.items() if not value]
        
        if missing:
            raise ValueError(
                f"Missing required configuration: {', '.join(missing)}. "
                f"Please check your .env file."
            )
    
    @classmethod
    def print_config(cls):
        """Prints non-sensitive configuration values for debugging."""
        print("=" * 50)
        print("Configuration Loaded:")
        print(f"  Database Host: {cls.DB_HOST}")
        print(f"  Database Name: {cls.DB_NAME}")
        print(f"  Assets to Track: {', '.join(cls.ASSETS_TO_TRACK)}")
        print(f"  Price Drop Threshold: {cls.PRICE_DROP_THRESHOLD}%")
        print(f"  Log Level: {cls.LOG_LEVEL}")
        print("=" * 50)
