#!/usr/bin/env python3
"""
Test script for the updated ARMP data scraper
"""

import logging
import json
import time
import sys
from pathlib import Path
from mn_geospatial_scraper import MNGeospatialScraper

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Run the ARMP data scraper test"""
    logger.info("Starting ARMP data scraper test")
    
    # Initialize the scraper
    scraper = MNGeospatialScraper()
    
    # Set a timeout for the test
    timeout_seconds = 120  # 2 minutes
    start_time = time.time()
    
    # Fetch ARMP data using the updated function
    logger.info(f"Fetching ARMP data from ArcGIS REST API (timeout: {timeout_seconds}s)")
    
    try:
        # Fetch with timeout monitoring
        result = None
        while time.time() - start_time < timeout_seconds:
            try:
                # Try to fetch the data
                result = scraper.fetch_mn_armp_data()
                if result:
                    break
                
                # If fetch failed but didn't raise an exception, wait a bit and retry
                logger.warning("Fetch attempt failed, retrying in 5 seconds...")
                time.sleep(5)
            except Exception as e:
                logger.error(f"Error during fetch: {e}")
                logger.warning("Retrying in 5 seconds...")
                time.sleep(5)
        
        # Check if we timed out
        if time.time() - start_time >= timeout_seconds:
            logger.error(f"Timeout after {timeout_seconds} seconds")
            sys.exit(1)
        
        # Process the result
        if result:
            logger.info("ARMP data fetch successful!")
            logger.info(f"Source URL: {result.get('source_url')}")
            logger.info(f"Total features: {result.get('feature_count')}")
            logger.info(f"GeoJSON path: {result.get('geojson')}")
            
            # Check if the GeoJSON file exists
            geojson_path = result.get('geojson')
            if geojson_path and Path(geojson_path).exists():
                logger.info(f"GeoJSON file exists at {geojson_path}")
                
                # Read the GeoJSON file and print some stats
                with open(geojson_path, 'r') as f:
                    geojson_data = json.load(f)
                    features = geojson_data.get('features', [])
                    logger.info(f"GeoJSON contains {len(features)} features")
                    
                    # Print layer distribution
                    layer_counts = {}
                    for feature in features:
                        layer_name = feature.get('properties', {}).get('layer_name', 'unknown')
                        layer_counts[layer_name] = layer_counts.get(layer_name, 0) + 1
                    
                    logger.info("Feature distribution by layer:")
                    for layer_name, count in layer_counts.items():
                        logger.info(f"  - {layer_name}: {count} features")
                        
                    # Success!
                    logger.info("Test completed successfully")
                    return True
            else:
                logger.error(f"GeoJSON file not found at {geojson_path}")
        else:
            logger.error("ARMP data fetch failed")
            
    except KeyboardInterrupt:
        logger.info("Test interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    
    return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
