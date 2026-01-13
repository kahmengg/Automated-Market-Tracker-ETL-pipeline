"""
Unit tests for the data extraction module.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.extract import CoinGeckoExtractor, extract_crypto_prices


class TestCoinGeckoExtractor:
    """Test cases for CoinGeckoExtractor class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.extractor = CoinGeckoExtractor()
    
    def teardown_method(self):
        """Clean up after tests."""
        self.extractor.close()
    
    @patch('requests.Session.get')
    def test_fetch_prices_success(self, mock_get):
        """Test successful price fetching."""
        # Mock API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'bitcoin': {
                'usd': 45000.50,
                'usd_market_cap': 880000000000,
                'usd_24h_vol': 25000000000,
                'usd_24h_change': -3.5
            }
        }
        mock_get.return_value = mock_response
        
        # Execute
        result = self.extractor.fetch_prices(['bitcoin'])
        
        # Assert
        assert len(result) == 1
        assert result[0]['asset_id'] == 'bitcoin'
        assert result[0]['price'] == 45000.50
        assert result[0]['market_cap'] == 880000000000
        assert 'timestamp' in result[0]
    
    @patch('requests.Session.get')
    def test_fetch_prices_multiple_assets(self, mock_get):
        """Test fetching prices for multiple assets."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'bitcoin': {
                'usd': 45000.50,
                'usd_market_cap': 880000000000,
                'usd_24h_vol': 25000000000,
                'usd_24h_change': -3.5
            },
            'ethereum': {
                'usd': 2500.75,
                'usd_market_cap': 300000000000,
                'usd_24h_vol': 12000000000,
                'usd_24h_change': 2.3
            }
        }
        mock_get.return_value = mock_response
        
        result = self.extractor.fetch_prices(['bitcoin', 'ethereum'])
        
        assert len(result) == 2
        asset_ids = [r['asset_id'] for r in result]
        assert 'bitcoin' in asset_ids
        assert 'ethereum' in asset_ids
    
    @patch('requests.Session.get')
    def test_fetch_prices_api_error(self, mock_get):
        """Test handling of API errors."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = Exception("API Error")
        mock_get.return_value = mock_response
        
        with pytest.raises(Exception):
            self.extractor.fetch_prices(['bitcoin'])
    
    @patch('requests.Session.get')
    def test_fetch_asset_details(self, mock_get):
        """Test fetching detailed asset information."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'id': 'bitcoin',
            'name': 'Bitcoin',
            'symbol': 'btc',
            'description': {'en': 'Bitcoin is a cryptocurrency'},
            'categories': ['Cryptocurrency'],
            'genesis_date': '2009-01-03'
        }
        mock_get.return_value = mock_response
        
        result = self.extractor.fetch_asset_details('bitcoin')
        
        assert result['asset_id'] == 'bitcoin'
        assert result['asset_name'] == 'Bitcoin'
        assert result['asset_symbol'] == 'BTC'


class TestExtractCryptoPrices:
    """Test cases for convenience functions."""
    
    @patch('src.extract.CoinGeckoExtractor')
    def test_extract_crypto_prices_default_assets(self, mock_extractor_class):
        """Test extraction with default asset list from config."""
        mock_instance = MagicMock()
        mock_instance.fetch_prices.return_value = [
            {'asset_id': 'bitcoin', 'price': 45000.50}
        ]
        mock_extractor_class.return_value = mock_instance
        
        result = extract_crypto_prices()
        
        assert mock_instance.fetch_prices.called
        assert mock_instance.close.called
    
    @patch('src.extract.CoinGeckoExtractor')
    def test_extract_crypto_prices_custom_assets(self, mock_extractor_class):
        """Test extraction with custom asset list."""
        mock_instance = MagicMock()
        mock_instance.fetch_prices.return_value = [
            {'asset_id': 'solana', 'price': 100.00}
        ]
        mock_extractor_class.return_value = mock_instance
        
        result = extract_crypto_prices(['solana'])
        
        mock_instance.fetch_prices.assert_called_with(['solana'])


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
