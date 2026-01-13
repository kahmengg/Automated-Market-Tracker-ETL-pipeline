"""
Unit tests for the data transformation module.
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
from src.transform import DataTransformer, transform_data


class TestDataTransformer:
    """Test cases for DataTransformer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.transformer = DataTransformer()
        
        self.sample_data = [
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
                'price_change_24h': 2.3,
                'timestamp': datetime.utcnow()
            }
        ]
    
    def test_clean_data_basic(self):
        """Test basic data cleaning functionality."""
        df = self.transformer.clean_data(self.sample_data)
        
        assert not df.empty
        assert len(df) == 2
        assert 'asset_id' in df.columns
        assert 'price' in df.columns
    
    def test_clean_data_removes_duplicates(self):
        """Test that duplicates are removed."""
        data_with_duplicates = self.sample_data + [self.sample_data[0].copy()]
        df = self.transformer.clean_data(data_with_duplicates)
        
        assert len(df) == 2  # Should remove the duplicate
    
    def test_clean_data_handles_missing_values(self):
        """Test handling of missing values."""
        data_with_nulls = self.sample_data.copy()
        data_with_nulls[0]['volume_24h'] = None
        
        df = self.transformer.clean_data(data_with_nulls)
        
        # volume_24h should be filled with 0
        assert df.iloc[0]['volume_24h'] == 0
    
    def test_validate_schema_success(self):
        """Test schema validation with valid data."""
        df = pd.DataFrame(self.sample_data)
        assert self.transformer.validate_schema(df) == True
    
    def test_validate_schema_missing_columns(self):
        """Test schema validation with missing required columns."""
        incomplete_data = [{'asset_id': 'bitcoin'}]
        df = pd.DataFrame(incomplete_data)
        
        with pytest.raises(ValueError, match="Missing required columns"):
            self.transformer.validate_schema(df)
    
    def test_standardize_timestamps(self):
        """Test timestamp standardization to UTC."""
        df = self.transformer.clean_data(self.sample_data)
        
        # Check that timestamp is timezone-aware UTC
        assert df['timestamp'].dt.tz is not None
        assert str(df['timestamp'].dt.tz) == 'UTC'
    
    def test_calculate_threshold_flags_with_24h_change(self):
        """Test threshold flag calculation using 24h change."""
        data = self.sample_data.copy()
        data[0]['price_change_24h'] = -6.0  # Exceeds 5% threshold
        
        df = self.transformer.clean_data(data)
        df = self.transformer.calculate_threshold_flags(df)
        
        assert df.iloc[0]['threshold_met'] == True
        assert df.iloc[1]['threshold_met'] == False
    
    def test_calculate_threshold_flags_with_historical_data(self):
        """Test threshold calculation with historical comparison."""
        current_data = [{
            'asset_id': 'bitcoin',
            'asset_name': 'Bitcoin',
            'asset_symbol': 'BTC',
            'price': 42000.00,  # Significant drop
            'timestamp': datetime.utcnow()
        }]
        
        historical_data = pd.DataFrame([{
            'asset_id': 'bitcoin',
            'price': 45000.00,  # Higher historical price
            'timestamp': datetime.utcnow() - timedelta(hours=1)
        }])
        
        df = self.transformer.clean_data(current_data)
        df = self.transformer.calculate_threshold_flags(df, historical_data)
        
        # Price dropped from 45000 to 42000 = -6.67%
        assert df.iloc[0]['threshold_met'] == True
    
    def test_add_derived_features(self):
        """Test addition of derived features."""
        df = self.transformer.clean_data(self.sample_data)
        df = self.transformer.add_derived_features(df)
        
        assert 'date' in df.columns
        assert 'hour' in df.columns
        assert 'day_of_week' in df.columns
    
    def test_transform_end_to_end(self):
        """Test complete transformation pipeline."""
        df = transform_data(self.sample_data)
        
        assert not df.empty
        assert len(df) == 2
        assert 'threshold_met' in df.columns
        assert df['timestamp'].dt.tz is not None
    
    def test_empty_data_handling(self):
        """Test handling of empty input data."""
        df = self.transformer.clean_data([])
        assert df.empty


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
