"""
Unit tests for the data loading module.
"""

import pytest
import pandas as pd
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from src.load import DatabaseLoader, load_data


class TestDatabaseLoader:
    """Test cases for DatabaseLoader class."""
    
    @pytest.fixture
    def mock_engine(self):
        """Mock SQLAlchemy engine."""
        with patch('src.load.create_engine') as mock:
            yield mock
    
    @pytest.fixture
    def loader(self, mock_engine):
        """Create DatabaseLoader instance with mocked engine."""
        return DatabaseLoader()
    
    def test_initialization(self, mock_engine):
        """Test DatabaseLoader initialization."""
        loader = DatabaseLoader()
        assert loader.engine is not None
        assert loader.SessionLocal is not None
    
    @patch('src.load.create_engine')
    def test_test_connection_success(self, mock_engine):
        """Test successful database connection test."""
        mock_conn = MagicMock()
        mock_result = MagicMock()
        mock_conn.execute.return_value = mock_result
        mock_engine.return_value.connect.return_value.__enter__.return_value = mock_conn
        
        loader = DatabaseLoader()
        assert loader.test_connection() == True
    
    @patch('src.load.create_engine')
    def test_test_connection_failure(self, mock_engine):
        """Test failed database connection."""
        mock_engine.return_value.connect.side_effect = Exception("Connection failed")
        
        loader = DatabaseLoader()
        assert loader.test_connection() == False
    
    def test_upsert_data_empty_dataframe(self, loader):
        """Test upserting empty DataFrame."""
        empty_df = pd.DataFrame()
        result = loader.upsert_data(empty_df)
        assert result == 0
    
    @patch('src.load.DatabaseLoader.get_session')
    def test_upsert_data_with_records(self, mock_session, loader):
        """Test upserting records."""
        test_data = pd.DataFrame([
            {
                'asset_id': 'bitcoin',
                'asset_name': 'Bitcoin',
                'asset_symbol': 'BTC',
                'price': 45000.50,
                'volume_24h': 25000000000,
                'market_cap': 880000000000,
                'timestamp': pd.Timestamp.utcnow(),
                'threshold_met': False
            }
        ])
        
        mock_session_instance = MagicMock()
        mock_result = MagicMock()
        mock_result.rowcount = 1
        mock_session_instance.execute.return_value = mock_result
        mock_session.return_value.__enter__.return_value = mock_session_instance
        
        rows = loader.upsert_data(test_data)
        assert rows == 1
    
    @patch('pandas.read_sql')
    def test_load_historical_data(self, mock_read_sql, loader):
        """Test loading historical data."""
        mock_df = pd.DataFrame([
            {
                'asset_id': 'bitcoin',
                'price': 45000.00,
                'timestamp': datetime.utcnow()
            }
        ])
        mock_read_sql.return_value = mock_df
        
        result = loader.load_historical_data(hours=24)
        assert not result.empty
        assert len(result) == 1
    
    @patch('pandas.read_sql')
    def test_get_latest_prices(self, mock_read_sql, loader):
        """Test getting latest prices."""
        mock_df = pd.DataFrame([
            {
                'asset_id': 'bitcoin',
                'price': 45000.00,
                'timestamp': datetime.utcnow()
            }
        ])
        mock_read_sql.return_value = mock_df
        
        result = loader.get_latest_prices()
        assert not result.empty


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
