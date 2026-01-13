"""
Main ETL Pipeline Orchestrator
Coordinates the extraction, transformation, and loading of market data.
"""

import sys
import time
from datetime import datetime
from typing import Dict, Optional

from src.extract import extract_crypto_prices, save_raw_data
from src.transform import transform_data
from src.load import DatabaseLoader, init_db
from src.alerts import AlertManager
from src.utils.logger import setup_logger
from src.utils.config import Config

logger = setup_logger('main')


class MarketTrackerPipeline:
    """Main ETL pipeline orchestrator."""
    
    def __init__(self):
        """Initialize the pipeline components."""
        logger.info("Initializing Market Tracker Pipeline")
        
        self.db_loader = None
        self.alert_manager = AlertManager()
        self.stats = {
            'extracted': 0,
            'transformed': 0,
            'loaded': 0,
            'breaches': 0,
            'duration': 0,
            'assets': []
        }
    
    def setup(self) -> bool:
        """
        Set up the pipeline (database connection, validation, etc.).
        
        Returns:
            bool: True if setup successful
        """
        logger.info("="*60)
        logger.info("PIPELINE SETUP")
        logger.info("="*60)
        
        try:
            # Validate configuration
            logger.info("Validating configuration...")
            Config.validate_config()
            Config.print_config()
            
            # Initialize database connection
            logger.info("Connecting to database...")
            self.db_loader = DatabaseLoader()
            
            if not self.db_loader.test_connection():
                raise Exception("Database connection failed")
            
            logger.info("✓ Setup completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Setup failed: {e}")
            return False
    
    def extract(self) -> Optional[list]:
        """
        Extract data from external APIs.
        
        Returns:
            Optional[list]: Extracted data or None if failed
        """
        logger.info("="*60)
        logger.info("EXTRACTION PHASE")
        logger.info("="*60)
        
        try:
            # Get assets to track from configuration
            assets = Config.ASSETS_TO_TRACK
            logger.info(f"Extracting prices for: {', '.join(assets)}")
            
            # Extract cryptocurrency prices
            data = extract_crypto_prices(assets)
            
            if not data:
                logger.warning("No data extracted")
                return None
            
            self.stats['extracted'] = len(data)
            self.stats['assets'] = assets
            
            logger.info(f"✓ Extracted {len(data)} records")
            
            # Save raw data for debugging
            save_raw_data(data)
            
            return data
            
        except Exception as e:
            logger.error(f"Extraction failed: {e}")
            self.alert_manager.send_pipeline_error_alert(str(e), "Extraction")
            return None
    
    def transform(self, raw_data: list) -> Optional['pd.DataFrame']:
        """
        Transform and clean the extracted data.
        
        Args:
            raw_data: Raw data from extraction
            
        Returns:
            Optional[pd.DataFrame]: Transformed data or None if failed
        """
        logger.info("="*60)
        logger.info("TRANSFORMATION PHASE")
        logger.info("="*60)
        
        try:
            # Load historical data for threshold calculations
            logger.info("Loading historical data...")
            historical_df = self.db_loader.load_historical_data(hours=24)
            
            # Transform data
            logger.info("Transforming data...")
            transformed_df = transform_data(raw_data, historical_df)
            
            if transformed_df.empty:
                logger.warning("No data after transformation")
                return None
            
            self.stats['transformed'] = len(transformed_df)
            
            # Check for threshold breaches
            breaches = transformed_df[transformed_df['threshold_met'] == True]
            self.stats['breaches'] = len(breaches)
            
            if not breaches.empty:
                logger.warning(f"⚠ {len(breaches)} threshold breaches detected!")
            
            logger.info(f"✓ Transformed {len(transformed_df)} records")
            
            return transformed_df
            
        except Exception as e:
            logger.error(f"Transformation failed: {e}")
            self.alert_manager.send_pipeline_error_alert(str(e), "Transformation")
            return None
    
    def load(self, transformed_df: 'pd.DataFrame') -> bool:
        """
        Load transformed data into the database.
        
        Args:
            transformed_df: Transformed DataFrame
            
        Returns:
            bool: True if load successful
        """
        logger.info("="*60)
        logger.info("LOADING PHASE")
        logger.info("="*60)
        
        try:
            # Upsert data into database
            logger.info("Loading data into database...")
            rows_loaded = self.db_loader.upsert_data(transformed_df)
            
            self.stats['loaded'] = rows_loaded
            
            logger.info(f"✓ Loaded {rows_loaded} records into database")
            
            return True
            
        except Exception as e:
            logger.error(f"Loading failed: {e}")
            self.alert_manager.send_pipeline_error_alert(str(e), "Loading")
            return False
    
    def send_alerts(self, transformed_df: 'pd.DataFrame'):
        """
        Send alerts for threshold breaches.
        
        Args:
            transformed_df: Transformed DataFrame with threshold flags
        """
        logger.info("="*60)
        logger.info("ALERT PHASE")
        logger.info("="*60)
        
        try:
            # Get threshold breaches
            breaches = transformed_df[transformed_df['threshold_met'] == True]
            
            if not breaches.empty:
                logger.info(f"Sending alerts for {len(breaches)} breaches...")
                success = self.alert_manager.send_price_drop_alert(breaches)
                
                if success:
                    logger.info("✓ Breach alerts sent successfully")
                else:
                    logger.warning("Failed to send breach alerts")
            else:
                logger.info("No breaches to alert on")
                
        except Exception as e:
            logger.error(f"Alert phase failed: {e}")
    
    def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up resources...")
        
        if self.db_loader:
            self.db_loader.close()
        
        logger.info("✓ Cleanup completed")
    
    def run(self) -> bool:
        """
        Execute the complete ETL pipeline.
        
        Returns:
            bool: True if pipeline executed successfully
        """
        start_time = time.time()
        
        logger.info("")
        logger.info("="*60)
        logger.info("STARTING MARKET TRACKER ETL PIPELINE")
        logger.info(f"Execution Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
        logger.info("="*60)
        logger.info("")
        
        try:
            # Setup
            if not self.setup():
                return False
            
            # Extract
            raw_data = self.extract()
            if not raw_data:
                return False
            
            # Transform
            transformed_df = self.transform(raw_data)
            if transformed_df is None:
                return False
            
            # Load
            if not self.load(transformed_df):
                return False
            
            # Send Alerts
            self.send_alerts(transformed_df)
            
            # Calculate execution time
            duration = time.time() - start_time
            self.stats['duration'] = round(duration, 2)
            
            # Log summary
            logger.info("")
            logger.info("="*60)
            logger.info("PIPELINE EXECUTION SUMMARY")
            logger.info("="*60)
            logger.info(f"Status: SUCCESS ✓")
            logger.info(f"Duration: {self.stats['duration']} seconds")
            logger.info(f"Records Extracted: {self.stats['extracted']}")
            logger.info(f"Records Transformed: {self.stats['transformed']}")
            logger.info(f"Records Loaded: {self.stats['loaded']}")
            logger.info(f"Threshold Breaches: {self.stats['breaches']}")
            logger.info(f"Assets Tracked: {', '.join(self.stats['assets'])}")
            logger.info("="*60)
            logger.info("")
            
            # Send success summary (optional, can be disabled)
            # self.alert_manager.send_pipeline_success_summary(self.stats)
            
            return True
            
        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}", exc_info=True)
            self.alert_manager.send_pipeline_error_alert(str(e), "Pipeline")
            return False
            
        finally:
            self.cleanup()


def main():
    """Main entry point for the pipeline."""
    try:
        pipeline = MarketTrackerPipeline()
        success = pipeline.run()
        
        # Exit with appropriate code
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Pipeline interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.critical(f"Critical error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
