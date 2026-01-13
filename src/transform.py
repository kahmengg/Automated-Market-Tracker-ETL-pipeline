"""
Data transformation module for cleaning and processing extracted data.
Implements data validation, type casting, and business logic calculations.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import warnings

from src.utils.logger import setup_logger
from src.utils.config import Config

logger = setup_logger('transformer')

# Suppress pandas warnings for cleaner output
warnings.filterwarnings('ignore', category=pd.errors.SettingWithCopyWarning)


class DataTransformer:
    """Handles data transformation and cleaning operations."""
    
    def __init__(self):
        """Initialize the data transformer."""
        self.required_columns = [
            'asset_id', 'price', 'timestamp'
        ]
        logger.info("Data transformer initialized")
    
    def validate_schema(self, df: pd.DataFrame) -> bool:
        """
        Validate that DataFrame contains required columns.
        
        Args:
            df: Input DataFrame
            
        Returns:
            bool: True if schema is valid
            
        Raises:
            ValueError: If required columns are missing
        """
        missing_cols = [col for col in self.required_columns if col not in df.columns]
        
        if missing_cols:
            error_msg = f"Missing required columns: {', '.join(missing_cols)}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        logger.info("Schema validation passed")
        return True
    
    def clean_data(self, data: List[Dict]) -> pd.DataFrame:
        """
        Convert raw data to DataFrame and perform initial cleaning.
        
        Args:
            data: List of dictionaries containing raw data
            
        Returns:
            pd.DataFrame: Cleaned DataFrame
        """
        logger.info(f"Starting data cleaning for {len(data)} records")
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        if df.empty:
            logger.warning("Empty dataset received")
            return df
        
        # Validate schema
        self.validate_schema(df)
        
        # Remove duplicates based on asset_id and timestamp
        initial_count = len(df)
        df = df.drop_duplicates(subset=['asset_id', 'timestamp'], keep='last')
        duplicates_removed = initial_count - len(df)
        
        if duplicates_removed > 0:
            logger.info(f"Removed {duplicates_removed} duplicate records")
        
        # Handle missing values
        df = self._handle_missing_values(df)
        
        # Standardize data types
        df = self._standardize_types(df)
        
        # Standardize timestamps to UTC
        df = self._standardize_timestamps(df)
        
        logger.info(f"Data cleaning completed. Final record count: {len(df)}")
        return df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle missing values in the dataset.
        
        Args:
            df: Input DataFrame
            
        Returns:
            pd.DataFrame: DataFrame with handled missing values
        """
        # Log missing values
        missing_counts = df.isnull().sum()
        if missing_counts.any():
            logger.warning("Missing values detected:")
            for col, count in missing_counts[missing_counts > 0].items():
                logger.warning(f"  {col}: {count} missing values")
        
        # Fill numeric columns with 0 or forward-fill
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if df[col].isnull().any():
                if col in ['price']:
                    # Critical columns - drop rows with missing values
                    df = df.dropna(subset=[col])
                    logger.warning(f"Dropped rows with missing {col}")
                else:
                    # Non-critical columns - fill with 0
                    df[col] = df[col].fillna(0)
        
        # Fill string columns with empty string or default
        string_cols = df.select_dtypes(include=['object']).columns
        for col in string_cols:
            if col not in ['timestamp']:
                df[col] = df[col].fillna('')
        
        return df
    
    def _standardize_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standardize data types for consistency.
        
        Args:
            df: Input DataFrame
            
        Returns:
            pd.DataFrame: DataFrame with standardized types
        """
        # Convert price columns to float
        price_columns = ['price', 'volume_24h', 'market_cap', 'price_change_24h']
        
        for col in price_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Ensure asset_id is string
        if 'asset_id' in df.columns:
            df['asset_id'] = df['asset_id'].astype(str)
        
        # Ensure symbol is uppercase
        if 'asset_symbol' in df.columns:
            df['asset_symbol'] = df['asset_symbol'].str.upper()
        
        logger.debug("Data types standardized")
        return df
    
    def _standardize_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standardize all timestamps to UTC timezone.
        
        Args:
            df: Input DataFrame
            
        Returns:
            pd.DataFrame: DataFrame with standardized timestamps
        """
        if 'timestamp' not in df.columns:
            return df
        
        # Convert to datetime if not already
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
        else:
            # Ensure UTC timezone
            if df['timestamp'].dt.tz is None:
                df['timestamp'] = df['timestamp'].dt.tz_localize('UTC')
            else:
                df['timestamp'] = df['timestamp'].dt.tz_convert('UTC')
        
        logger.debug("Timestamps standardized to UTC")
        return df
    
    def calculate_threshold_flags(
        self,
        df: pd.DataFrame,
        historical_df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        """
        Calculate threshold_met flag based on price changes.
        
        Args:
            df: Current DataFrame
            historical_df: Historical data for comparison (optional)
            
        Returns:
            pd.DataFrame: DataFrame with threshold_met column
        """
        logger.info("Calculating threshold flags")
        
        df = df.copy()
        df['threshold_met'] = False
        
        if historical_df is not None and not historical_df.empty:
            # Compare with historical data
            for idx, row in df.iterrows():
                asset_id = row['asset_id']
                current_price = row['price']
                
                # Get price from 1 hour ago
                one_hour_ago = row['timestamp'] - timedelta(hours=1)
                
                historical_prices = historical_df[
                    (historical_df['asset_id'] == asset_id) &
                    (historical_df['timestamp'] >= one_hour_ago) &
                    (historical_df['timestamp'] < row['timestamp'])
                ]
                
                if not historical_prices.empty:
                    # Use the most recent historical price
                    old_price = historical_prices.sort_values('timestamp').iloc[-1]['price']
                    
                    # Calculate percentage change
                    if old_price > 0:
                        price_change_pct = ((current_price - old_price) / old_price) * 100
                        
                        # Check if drop exceeds threshold
                        if price_change_pct <= -Config.PRICE_DROP_THRESHOLD:
                            df.at[idx, 'threshold_met'] = True
                            logger.warning(
                                f"Threshold breach detected for {asset_id}: "
                                f"{price_change_pct:.2f}% drop"
                            )
        else:
            # Use 24h change from API if available
            if 'price_change_24h' in df.columns:
                df['threshold_met'] = df['price_change_24h'] <= -Config.PRICE_DROP_THRESHOLD
                
                breaches = df[df['threshold_met']]
                if not breaches.empty:
                    logger.warning(f"Found {len(breaches)} threshold breaches")
        
        return df
    
    def calculate_moving_averages(self, df: pd.DataFrame, windows: List[int] = None) -> pd.DataFrame:
        """
        Calculate moving averages for price data.
        
        Args:
            df: Input DataFrame
            windows: List of window sizes (e.g., [7, 30, 90])
            
        Returns:
            pd.DataFrame: DataFrame with moving average columns
        """
        if windows is None:
            windows = [7, 30]
        
        logger.info(f"Calculating moving averages for windows: {windows}")
        
        df = df.copy()
        df = df.sort_values(['asset_id', 'timestamp'])
        
        for window in windows:
            col_name = f'ma_{window}d'
            df[col_name] = df.groupby('asset_id')['price'].transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            )
        
        return df
    
    def add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add derived features for analysis.
        
        Args:
            df: Input DataFrame
            
        Returns:
            pd.DataFrame: DataFrame with derived features
        """
        logger.info("Adding derived features")
        
        df = df.copy()
        
        # Add date components for time-based analysis
        df['date'] = df['timestamp'].dt.date
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        
        # Calculate price-to-market-cap ratio
        if 'market_cap' in df.columns and 'price' in df.columns:
            df['price_mcap_ratio'] = df['price'] / df['market_cap'].replace(0, np.nan)
        
        # Volume rank within each timestamp
        if 'volume_24h' in df.columns:
            df['volume_rank'] = df.groupby('timestamp')['volume_24h'].rank(
                ascending=False, method='dense'
            )
        
        return df
    
    def transform(
        self,
        data: List[Dict],
        historical_df: Optional[pd.DataFrame] = None,
        include_features: bool = False
    ) -> pd.DataFrame:
        """
        Main transformation pipeline.
        
        Args:
            data: Raw data from extraction
            historical_df: Historical data for threshold calculations
            include_features: Whether to include derived features
            
        Returns:
            pd.DataFrame: Transformed data ready for loading
        """
        logger.info("Starting transformation pipeline")
        
        # Clean data
        df = self.clean_data(data)
        
        if df.empty:
            logger.warning("No data to transform")
            return df
        
        # Calculate threshold flags
        df = self.calculate_threshold_flags(df, historical_df)
        
        # Add derived features if requested
        if include_features:
            df = self.add_derived_features(df)
        
        logger.info(f"Transformation completed. Output records: {len(df)}")
        return df
    
    def save_processed_data(self, df: pd.DataFrame, filename: Optional[str] = None):
        """
        Save processed data to CSV.
        
        Args:
            df: DataFrame to save
            filename: Optional custom filename
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"processed_data_{timestamp}.csv"
        
        filepath = Config.PROCESSED_DATA_DIR / filename
        df.to_csv(filepath, index=False)
        
        logger.info(f"Saved processed data to: {filepath}")


def transform_data(
    data: List[Dict],
    historical_df: Optional[pd.DataFrame] = None
) -> pd.DataFrame:
    """
    Convenience function for data transformation.
    
    Args:
        data: Raw data from extraction
        historical_df: Historical data for comparisons
        
    Returns:
        pd.DataFrame: Transformed DataFrame
    """
    transformer = DataTransformer()
    return transformer.transform(data, historical_df)


if __name__ == '__main__':
    # Test the transformer
    logger.info("Testing Data Transformer...")
    
    # Sample test data
    test_data = [
        {
            'asset_id': 'bitcoin',
            'asset_name': 'Bitcoin',
            'asset_symbol': 'BTC',
            'price': 45000.50,
            'volume_24h': 25000000000,
            'market_cap': 880000000000,
            'price_change_24h': -3.5,
            'timestamp': datetime.utcnow()
        },
        {
            'asset_id': 'ethereum',
            'asset_name': 'Ethereum',
            'asset_symbol': 'ETH',
            'price': 2500.75,
            'volume_24h': 12000000000,
            'market_cap': 300000000000,
            'price_change_24h': -6.2,  # Exceeds threshold
            'timestamp': datetime.utcnow()
        }
    ]
    
    try:
        df = transform_data(test_data)
        
        print("\n" + "="*60)
        print("TRANSFORMED DATA:")
        print("="*60)
        print(df.to_string())
        
        print("\n" + "="*60)
        print("DATA INFO:")
        print("="*60)
        print(df.info())
        
        print("\n" + "="*60)
        print("THRESHOLD BREACHES:")
        print("="*60)
        breaches = df[df['threshold_met'] == True]
        if not breaches.empty:
            print(breaches[['asset_id', 'price', 'price_change_24h', 'threshold_met']])
        else:
            print("No threshold breaches detected")
        
        print("\n" + "="*60)
        print("✓ Transformation test completed successfully!")
        print("="*60)
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"\n✗ Transformation test failed: {e}")
