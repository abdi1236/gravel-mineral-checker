#!/usr/bin/env python3
"""
Test script for the Minnesota Geospatial Scraper
This script tests the scraper's ability to fetch data from various sources
and helps diagnose issues with specific data sources or counties.
"""

import os
import sys
import json
import time
import argparse
import logging
from pathlib import Path

# Import the scraper module
import mn_geospatial_scraper as scraper
from fallback_data import generate_fallback_data
from config import DEFAULT_COUNTIES, DATA_DIR, MINERAL_DATA_PATH

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('scraper_test.log')
    ]
)
logger = logging.getLogger('scraper_test')

def test_single_county(county):
    """Test scraper for a single county and report results"""
    logger.info(f"Testing scraper for county: {county}")
    
    start_time = time.time()
    try:
        # Create an instance of the scraper
        mn_scraper = scraper.MNGeospatialScraper()
        
        # Run the scraper for this county - try parcel data as it's county-specific
        county_data = mn_scraper.fetch_mn_parcel_data(county)
        
        if county_data and isinstance(county_data, dict) and county_data.get('geojson'):
            geojson_path = county_data.get('geojson')
            # Check if the file exists and has features
            if os.path.exists(geojson_path):
                with open(geojson_path, 'r') as f:
                    data = json.load(f)
                if 'features' in data and len(data['features']) > 0:
                    feature_count = len(data['features'])
                    logger.info(f"✅ Success! Found {feature_count} features for {county}")
                    return True, feature_count
        
        logger.warning(f"⚠️ No features found for {county}")
        return False, 0
    except Exception as e:
        logger.error(f"❌ Error fetching data for {county}: {str(e)}")
        return False, 0
    finally:
        elapsed = time.time() - start_time
        logger.info(f"Time taken for {county}: {elapsed:.2f} seconds")

def test_all_data_sources():
    """Test all individual data sources used by the scraper"""
    logger.info("Testing all data sources...")
    
    results = {}
    
    # Create an instance of the scraper
    mn_scraper = scraper.MNGeospatialScraper()
    
    # Test each data source function
    data_sources = [
        ('MN Aggregate Resource Mapping', mn_scraper.fetch_mn_armp_data),
        ('MN Mineral Leases', mn_scraper.fetch_mn_mineral_leases),
        ('MN School Trust Lands', mn_scraper.fetch_mn_school_trust_lands),
        ('MN Peat Leases', mn_scraper.fetch_mn_peat_leases),
        ('USGS Mineral Resources', mn_scraper.fetch_usgs_mrds_data),
        ('BLM Mining Claims', mn_scraper.fetch_blm_mining_claims),
    ]
    
    for name, func in data_sources:
        logger.info(f"Testing data source: {name}")
        start_time = time.time()
        
        try:
            data = func()
            if data and isinstance(data, dict) and 'features' in data:
                feature_count = len(data['features'])
                logger.info(f"✅ {name}: Success! Found {feature_count} features")
                results[name] = {
                    'status': 'success',
                    'feature_count': feature_count,
                    'time': time.time() - start_time
                }
            else:
                logger.warning(f"⚠️ {name}: No features found")
                results[name] = {
                    'status': 'empty',
                    'time': time.time() - start_time
                }
        except Exception as e:
            logger.error(f"❌ {name}: Error - {str(e)}")
            results[name] = {
                'status': 'error',
                'error': str(e),
                'time': time.time() - start_time
            }
    
    return results

def verify_geojson(file_path):
    """Verify that the GeoJSON file is valid"""
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        if not isinstance(data, dict):
            return False, "Not a JSON object"
        
        if data.get('type') != 'FeatureCollection':
            return False, "Not a GeoJSON FeatureCollection"
        
        if 'features' not in data or not isinstance(data['features'], list):
            return False, "Missing features array"
        
        feature_count = len(data['features'])
        return True, f"Valid GeoJSON with {feature_count} features"
    except json.JSONDecodeError:
        return False, "Invalid JSON format"
    except Exception as e:
        return False, f"Error: {str(e)}"

def main():
    parser = argparse.ArgumentParser(description='Test the Minnesota Geospatial Scraper')
    parser.add_argument('--county', help='Test a specific county')
    parser.add_argument('--all-counties', action='store_true', help='Test all counties')
    parser.add_argument('--data-sources', action='store_true', help='Test all data sources')
    parser.add_argument('--verify', action='store_true', help='Verify existing GeoJSON file')
    parser.add_argument('--generate-fallback', action='store_true', help='Generate fallback data')
    args = parser.parse_args()
    
    # Create data directory if it doesn't exist
    os.makedirs(DATA_DIR, exist_ok=True)
    
    if args.verify:
        logger.info(f"Verifying GeoJSON file: {MINERAL_DATA_PATH}")
        if os.path.exists(MINERAL_DATA_PATH):
            valid, message = verify_geojson(MINERAL_DATA_PATH)
            if valid:
                logger.info(f"✅ {message}")
            else:
                logger.error(f"❌ {message}")
        else:
            logger.error(f"❌ File does not exist: {MINERAL_DATA_PATH}")
    
    if args.generate_fallback:
        logger.info("Generating fallback data...")
        generate_fallback_data(MINERAL_DATA_PATH)
        logger.info(f"Fallback data generated at: {MINERAL_DATA_PATH}")
        valid, message = verify_geojson(MINERAL_DATA_PATH)
        if valid:
            logger.info(f"✅ {message}")
        else:
            logger.error(f"❌ {message}")
    
    if args.data_sources:
        results = test_all_data_sources()
        
        # Print summary
        logger.info("\n===== DATA SOURCE TEST SUMMARY =====")
        for name, result in results.items():
            status = result['status']
            if status == 'success':
                logger.info(f"✅ {name}: {result['feature_count']} features in {result['time']:.2f}s")
            elif status == 'empty':
                logger.warning(f"⚠️ {name}: No features in {result['time']:.2f}s")
            else:
                logger.error(f"❌ {name}: Error - {result['error']} in {result['time']:.2f}s")
    
    if args.county:
        success, count = test_single_county(args.county)
        if success:
            logger.info(f"✅ County {args.county} test passed with {count} features")
        else:
            logger.error(f"❌ County {args.county} test failed")
    
    if args.all_counties:
        logger.info("Testing all counties...")
        results = {}
        for county in DEFAULT_COUNTIES:
            success, count = test_single_county(county)
            results[county] = {'success': success, 'count': count}
        
        # Print summary
        success_count = sum(1 for r in results.values() if r['success'])
        logger.info(f"\n===== COUNTY TEST SUMMARY =====")
        logger.info(f"Total counties: {len(results)}")
        logger.info(f"Successful: {success_count}")
        logger.info(f"Failed: {len(results) - success_count}")
        
        # List failed counties
        failed = [county for county, r in results.items() if not r['success']]
        if failed:
            logger.info(f"Failed counties: {', '.join(failed)}")
    
    if not any([args.county, args.all_counties, args.data_sources, args.verify, args.generate_fallback]):
        # Default: test the default counties
        logger.info(f"Testing default counties: {DEFAULT_COUNTIES}")
        for county in DEFAULT_COUNTIES:
            test_single_county(county)

if __name__ == "__main__":
    main()
