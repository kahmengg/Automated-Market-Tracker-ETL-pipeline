"""
Data loading module for persisting transformed data to PostgreSQL database.
Implements connection pooling, upsert logic, and transaction management.
"""

import pandas as pd
from datetime import datetime
from typing import Optional, List, Dict
from contextlib import contextmanager
from sqlalchemy import create_engine, text, Column, Integer, String, Numeric, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from src.utils.logger import setup_logger
from src.utils.config import Config

logger = setup_logger('loader')

Base = declarative_base()


class AssetPrice(Base):
    """SQLAlchemy model for asset_prices table."""
    
    __tablename__ = 'asset_prices'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(String(50), nullable=False)
    asset_name = Column(String(100))
    asset_symbol = Column(String(10))
    price = Column(Numeric(18, 8), nullable=False)
    volume_24h = Column(Numeric(18, 2))
    market_cap = Column(Numeric(20, 2))
    price_change_24h = Column(Numeric(10, 4))
    timestamp = Column(DateTime(timezone=True), nullable=False)
    threshold_met = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class DatabaseLoader:
    """Handles database operations for loading transformed data."""
    
    def __init__(self):
        """Initialize database connection."""
        self.connection_string = Config.get_db_connection_string()
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """Create SQLAlchemy engine with connection pooling."""
        try:
            self.engine = create_engine(
                self.connection_string,
                pool_pre_ping=True,  # Verify connections before using
                pool_size=5,  # Connection pool size
                max_overflow=10,  # Max overflow connections
                pool_recycle=3600,  # Recycle connections after 1 hour
                echo=False  # Set to True for SQL query logging
            )
            
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info("Database engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database engine: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Session:
        """
        Context manager for database sessions.
        
        Yields:
            Session: SQLAlchemy session
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Session error: {e}")
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        """
        Test database connectivity.
        
        Returns:
            bool: True if connection successful
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def create_database_if_not_exists(self):
        """Create the database if it doesn't exist."""
        try:
            # Connect to PostgreSQL server (not specific database)
            conn = psycopg2.connect(
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                database='postgres'  # Connect to default database
            )
            conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            cursor = conn.cursor()
            
            # Check if database exists
            cursor.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (Config.DB_NAME,)
            )
            
            if not cursor.fetchone():
                cursor.execute(f'CREATE DATABASE {Config.DB_NAME}')
                logger.info(f"Created database: {Config.DB_NAME}")
            else:
                logger.info(f"Database {Config.DB_NAME} already exists")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.warning(f"Could not create database: {e}")
    
    def init_schema(self):
        """Initialize database schema using SQLAlchemy models."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database schema initialized")
        except Exception as e:
            logger.error(f"Failed to initialize schema: {e}")
            raise
    
    def execute_sql_file(self, sql_file_path: str):
        """
        Execute SQL commands from a file.
        
        Args:
            sql_file_path: Path to SQL file
        """
        try:
            with open(sql_file_path, 'r') as f:
                sql_commands = f.read()
            
            with self.engine.connect() as conn:
                # Split by semicolon and execute each statement
                for statement in sql_commands.split(';'):
                    statement = statement.strip()
                    if statement:
                        conn.execute(text(statement))
                conn.commit()
            
            logger.info(f"Executed SQL file: {sql_file_path}")
            
        except Exception as e:
            logger.error(f"Failed to execute SQL file: {e}")
            raise
    
    def upsert_data(self, df: pd.DataFrame) -> int:
        """
        Insert or update data using PostgreSQL's ON CONFLICT clause.
        
        Args:
            df: DataFrame containing data to upsert
            
        Returns:
            int: Number of rows affected
        """
        if df.empty:
            logger.warning("Empty DataFrame provided for upsert")
            return 0
        
        logger.info(f"Upserting {len(df)} records")
        
        # Ensure timestamp columns are timezone-aware
        if 'timestamp' in df.columns:
            if df['timestamp'].dt.tz is None:
                df['timestamp'] = df['timestamp'].dt.tz_localize('UTC')
        
        # Convert DataFrame to list of dictionaries
        records = df.to_dict('records')
        
        # Clean None values and convert timestamps
        for record in records:
            # Remove any extra columns not in the model
            valid_columns = [
                'asset_id', 'asset_name', 'asset_symbol', 'price',
                'volume_24h', 'market_cap', 'price_change_24h',
                'timestamp', 'threshold_met'
            ]
            record_clean = {k: v for k, v in record.items() if k in valid_columns}
            
            # Convert timestamps to datetime objects
            if 'timestamp' in record_clean and isinstance(record_clean['timestamp'], pd.Timestamp):
                record_clean['timestamp'] = record_clean['timestamp'].to_pydatetime()
            
            record.clear()
            record.update(record_clean)
        
        try:
            with self.get_session() as session:
                # Build upsert statement
                stmt = insert(AssetPrice).values(records)
                
                # On conflict, update all columns except id
                update_dict = {
                    c.name: c
                    for c in stmt.excluded
                    if c.name not in ['id', 'created_at']
                }
                
                stmt = stmt.on_conflict_do_update(
                    index_elements=['asset_id', 'timestamp'],
                    set_=update_dict
                )
                
                result = session.execute(stmt)
                rows_affected = result.rowcount
                
                logger.info(f"Successfully upserted {rows_affected} records")
                return rows_affected
                
        except SQLAlchemyError as e:
            logger.error(f"Database upsert failed: {e}")
            raise
    
    def load_historical_data(
        self,
        asset_id: Optional[str] = None,
        hours: int = 24
    ) -> pd.DataFrame:
        """
        Load historical data from the database.
        
        Args:
            asset_id: Specific asset to load (optional)
            hours: Number of hours of historical data to load
            
        Returns:
            pd.DataFrame: Historical price data
        """
        logger.info(f"Loading historical data for last {hours} hours")
        
        query = """
            SELECT 
                asset_id,
                asset_name,
                asset_symbol,
                price,
                volume_24h,
                market_cap,
                price_change_24h,
                timestamp,
                threshold_met
            FROM asset_prices
            WHERE timestamp >= NOW() - INTERVAL '{hours} hours'
        """.format(hours=hours)
        
        if asset_id:
            query += f" AND asset_id = '{asset_id}'"
        
        query += " ORDER BY timestamp DESC"
        
        try:
            df = pd.read_sql(query, self.engine)
            logger.info(f"Loaded {len(df)} historical records")
            return df
        except Exception as e:
            logger.error(f"Failed to load historical data: {e}")
            return pd.DataFrame()
    
    def get_latest_prices(self) -> pd.DataFrame:
        """
        Get the most recent price for each asset.
        
        Returns:
            pd.DataFrame: Latest prices for all assets
        """
        query = """
            SELECT DISTINCT ON (asset_id)
                asset_id,
                asset_name,
                asset_symbol,
                price,
                volume_24h,
                market_cap,
                timestamp
            FROM asset_prices
            ORDER BY asset_id, timestamp DESC
        """
        
        try:
            df = pd.read_sql(query, self.engine)
            logger.info(f"Retrieved latest prices for {len(df)} assets")
            return df
        except Exception as e:
            logger.error(f"Failed to get latest prices: {e}")
            return pd.DataFrame()
    
    def get_threshold_breaches(self, hours: int = 24) -> pd.DataFrame:
        """
        Get all threshold breaches within specified time period.
        
        Args:
            hours: Number of hours to look back
            
        Returns:
            pd.DataFrame: Records where threshold was met
        """
        query = f"""
            SELECT 
                asset_id,
                asset_name,
                price,
                price_change_24h,
                timestamp
            FROM asset_prices
            WHERE threshold_met = TRUE
            AND timestamp >= NOW() - INTERVAL '{hours} hours'
            ORDER BY timestamp DESC
        """
        
        try:
            df = pd.read_sql(query, self.engine)
            logger.info(f"Found {len(df)} threshold breaches in last {hours} hours")
            return df
        except Exception as e:
            logger.error(f"Failed to get threshold breaches: {e}")
            return pd.DataFrame()
    
    def close(self):
        """Close database connections."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed")


def init_db():
    """Initialize the database and create schema."""
    logger.info("Initializing database...")
    
    loader = DatabaseLoader()
    
    try:
        # Create database if needed
        loader.create_database_if_not_exists()
        
        # Test connection
        if not loader.test_connection():
            raise Exception("Database connection failed")
        
        # Initialize schema using SQLAlchemy
        loader.init_schema()
        
        logger.info("Database initialization completed successfully")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise
    finally:
        loader.close()


def load_data(df: pd.DataFrame) -> int:
    """
    Convenience function to load data into database.
    
    Args:
        df: DataFrame to load
        
    Returns:
        int: Number of rows loaded
    """
    loader = DatabaseLoader()
    
    try:
        rows = loader.upsert_data(df)
        return rows
    finally:
        loader.close()


if __name__ == '__main__':
    # Test the loader
    logger.info("Testing Database Loader...")
    
    try:
        # Initialize database
        init_db()
        
        # Create test data
        test_data = pd.DataFrame([
            {
                'asset_id': 'bitcoin',
                'asset_name': 'Bitcoin',
                'asset_symbol': 'BTC',
                'price': 45000.50,
                'volume_24h': 25000000000,
                'market_cap': 880000000000,
                'price_change_24h': -3.5,
                'timestamp': pd.Timestamp.utcnow(),
                'threshold_met': False
            }
        ])
        
        # Test upsert
        loader = DatabaseLoader()
        rows = loader.upsert_data(test_data)
        
        print("\n" + "="*60)
        print(f"✓ Upserted {rows} rows")
        print("="*60)
        
        # Test retrieval
        latest = loader.get_latest_prices()
        print("\nLatest Prices:")
        print(latest.to_string())
        
        print("\n" + "="*60)
        print("✓ Database loader test completed successfully!")
        print("="*60)
        
        loader.close()
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"\n✗ Database loader test failed: {e}")
