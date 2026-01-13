"""
Data extraction module for fetching asset prices from external APIs.
Implements retry logic and error handling for robust API interactions.
"""

import requests
import time
import json
from datetime import datetime
from typing import Dict, List, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.utils.logger import setup_logger
from src.utils.config import Config

logger = setup_logger('extractor')


class APIExtractor:
    """Base class for API data extraction with common functionality."""
    
    def __init__(self, base_url: str, api_key: Optional[str] = None):
        """
        Initialize the API extractor.
        
        Args:
            base_url: Base URL for the API
            api_key: Optional API key for authentication
        """
        self.base_url = base_url
        self.api_key = api_key
        self.session = requests.Session()
        
        # Set default headers
        self.session.headers.update({
            'User-Agent': 'Market-Tracker-ETL/1.0',
            'Accept': 'application/json'
        })
        
        if self.api_key:
            self.session.headers.update({'Authorization': f'Bearer {self.api_key}'})
    
    @retry(
        stop=stop_after_attempt(Config.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=Config.RETRY_DELAY, max=10),
        retry=retry_if_exception_type((requests.exceptions.RequestException, requests.exceptions.Timeout)),
        reraise=True
    )
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """
        Make HTTP GET request with retry logic.
        
        Args:
            endpoint: API endpoint to call
            params: Query parameters
            
        Returns:
            Dict: JSON response from the API
            
        Raises:
            requests.exceptions.RequestException: If request fails after retries
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        logger.debug(f"Making request to: {url}")
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            logger.info(f"Successfully fetched data from {endpoint}")
            return response.json()
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error occurred: {e}")
            logger.error(f"Response content: {response.text}")
            raise
        except requests.exceptions.Timeout as e:
            logger.warning(f"Request timeout for {url}. Retrying...")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise
    
    def close(self):
        """Close the session."""
        self.session.close()


class CoinGeckoExtractor(APIExtractor):
    """Extractor for CoinGecko API to fetch cryptocurrency prices."""
    
    def __init__(self):
        """Initialize CoinGecko API extractor."""
        super().__init__(base_url=Config.COINGECKO_BASE_URL)
        logger.info("CoinGecko extractor initialized")
    
    def fetch_prices(self, asset_ids: List[str]) -> List[Dict]:
        """
        Fetch current prices for specified assets.
        
        Args:
            asset_ids: List of asset IDs (e.g., ['bitcoin', 'ethereum'])
            
        Returns:
            List[Dict]: List of price data dictionaries
        """
        logger.info(f"Fetching prices for {len(asset_ids)} assets: {', '.join(asset_ids)}")
        
        params = {
            'ids': ','.join(asset_ids),
            'vs_currencies': 'usd',
            'include_market_cap': 'true',
            'include_24hr_vol': 'true',
            'include_24hr_change': 'true',
            'include_last_updated_at': 'true'
        }
        
        try:
            response = self._make_request('simple/price', params=params)
            
            # Transform response into standardized format
            results = []
            timestamp = datetime.utcnow()
            
            for asset_id, data in response.items():
                record = {
                    'asset_id': asset_id,
                    'asset_name': asset_id.replace('-', ' ').title(),
                    'asset_symbol': asset_id[:3].upper(),
                    'price': data.get('usd', 0),
                    'market_cap': data.get('usd_market_cap'),
                    'volume_24h': data.get('usd_24h_vol'),
                    'price_change_24h': data.get('usd_24h_change'),
                    'timestamp': timestamp,
                    'source': 'coingecko'
                }
                results.append(record)
            
            logger.info(f"Successfully extracted {len(results)} price records")
            return results
            
        except Exception as e:
            logger.error(f"Failed to fetch prices: {e}")
            raise
    
    def fetch_asset_details(self, asset_id: str) -> Dict:
        """
        Fetch detailed information about a specific asset.
        
        Args:
            asset_id: Asset identifier
            
        Returns:
            Dict: Detailed asset information
        """
        logger.info(f"Fetching details for asset: {asset_id}")
        
        try:
            response = self._make_request(f'coins/{asset_id}', params={
                'localization': 'false',
                'tickers': 'false',
                'community_data': 'false',
                'developer_data': 'false'
            })
            
            return {
                'asset_id': response.get('id'),
                'asset_name': response.get('name'),
                'asset_symbol': response.get('symbol', '').upper(),
                'description': response.get('description', {}).get('en', '')[:500],
                'categories': response.get('categories', []),
                'genesis_date': response.get('genesis_date')
            }
            
        except Exception as e:
            logger.warning(f"Failed to fetch details for {asset_id}: {e}")
            return {}


class AlphaVantageExtractor(APIExtractor):
    """Extractor for Alpha Vantage API to fetch stock prices."""
    
    def __init__(self):
        """Initialize Alpha Vantage API extractor."""
        super().__init__(
            base_url='https://www.alphavantage.co/query',
            api_key=Config.ALPHA_VANTAGE_API_KEY
        )
        logger.info("Alpha Vantage extractor initialized")
    
    def fetch_stock_price(self, symbol: str) -> Optional[Dict]:
        """
        Fetch current stock price for a given symbol.
        
        Args:
            symbol: Stock ticker symbol (e.g., 'AAPL', 'GOOGL')
            
        Returns:
            Optional[Dict]: Price data or None if not available
        """
        logger.info(f"Fetching stock price for: {symbol}")
        
        params = {
            'function': 'GLOBAL_QUOTE',
            'symbol': symbol,
            'apikey': self.api_key
        }
        
        try:
            response = self._make_request('', params=params)
            
            if 'Global Quote' not in response or not response['Global Quote']:
                logger.warning(f"No data returned for {symbol}")
                return None
            
            quote = response['Global Quote']
            
            return {
                'asset_id': symbol.lower(),
                'asset_name': symbol,
                'asset_symbol': symbol,
                'price': float(quote.get('05. price', 0)),
                'volume_24h': float(quote.get('06. volume', 0)),
                'price_change_24h': float(quote.get('10. change percent', '0').rstrip('%')),
                'timestamp': datetime.utcnow(),
                'source': 'alphavantage'
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch stock price for {symbol}: {e}")
            return None


def extract_crypto_prices(asset_ids: Optional[List[str]] = None) -> List[Dict]:
    """
    Convenience function to extract cryptocurrency prices.
    
    Args:
        asset_ids: List of asset IDs to fetch. If None, uses config defaults.
        
    Returns:
        List[Dict]: List of price records
    """
    if asset_ids is None:
        asset_ids = Config.ASSETS_TO_TRACK
    
    extractor = CoinGeckoExtractor()
    
    try:
        prices = extractor.fetch_prices(asset_ids)
        return prices
    finally:
        extractor.close()


def save_raw_data(data: List[Dict], filename: Optional[str] = None):
    """
    Save raw extracted data to JSON file for backup/debugging.
    
    Args:
        data: Data to save
        filename: Optional custom filename
    """
    if filename is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"raw_data_{timestamp}.json"
    
    filepath = Config.RAW_DATA_DIR / filename
    
    # Convert datetime objects to strings for JSON serialization
    serializable_data = []
    for record in data:
        record_copy = record.copy()
        if isinstance(record_copy.get('timestamp'), datetime):
            record_copy['timestamp'] = record_copy['timestamp'].isoformat()
        serializable_data.append(record_copy)
    
    with open(filepath, 'w') as f:
        json.dump(serializable_data, f, indent=2)
    
    logger.info(f"Saved raw data to: {filepath}")


if __name__ == '__main__':
    # Test the extractor
    logger.info("Testing CoinGecko Extractor...")
    
    try:
        prices = extract_crypto_prices(['bitcoin', 'ethereum', 'solana'])
        
        print("\n" + "="*60)
        print("EXTRACTED PRICE DATA:")
        print("="*60)
        
        for price in prices:
            print(f"\nAsset: {price['asset_name']} ({price['asset_symbol']})")
            print(f"  Price: ${price['price']:,.2f}")
            print(f"  24h Change: {price['price_change_24h']:.2f}%")
            print(f"  Volume: ${price['volume_24h']:,.0f}")
            print(f"  Market Cap: ${price['market_cap']:,.0f}")
            print(f"  Timestamp: {price['timestamp']}")
        
        # Save raw data
        save_raw_data(prices)
        
        print("\n" + "="*60)
        print("✓ Extraction test completed successfully!")
        print("="*60)
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        print(f"\n✗ Extraction test failed: {e}")
