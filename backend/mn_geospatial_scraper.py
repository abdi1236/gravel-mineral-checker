"""
Minnesota Geospatial Data Scraper

This module provides tools to scrape and process geospatial data from various Minnesota sources:
1. Minnesota Geospatial Commons
2. Minnesota DNR Lands & Minerals Division
3. Minnesota Geological Survey
4. USGS Mineral Resources
5. BLM Geospatial Hub
6. County GIS Portals

The data is processed into standardized GeoJSON format for use in the mineral rights checker application.
"""

import os
import json
import time
import requests
import zipfile
import shutil
import logging
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
from urllib.parse import urljoin

import geopandas as gpd
import pandas as pd
from bs4 import BeautifulSoup

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directory
DATA_DIR = BASE_DIR / 'data'
DATA_DIR.mkdir(exist_ok=True)

# Processed data directory (for final GeoJSON files)
PROCESSED_DIR = DATA_DIR / 'processed'
PROCESSED_DIR.mkdir(exist_ok=True)

# Cache directory for downloaded files
CACHE_DIR = DATA_DIR / 'cache'
CACHE_DIR.mkdir(exist_ok=True, parents=True)

# URLs for data sources
MN_GEOSPATIAL_COMMONS_URL = "https://gisdata.mn.gov/"
MN_DNR_LANDS_MINERALS_URL = "https://www.dnr.state.mn.us/lands_minerals/"
MN_DNR_AGGREGATE_URL = "https://www.dnr.state.mn.us/lands_minerals/aggregate_maps/index.html"
# ArcGIS REST API URLs for ARMP data
MN_DNR_ARCGIS_REST_URL = "https://arcgis.dnr.state.mn.us/host/rest/services"
MN_DNR_ARMP_MAPSERVER_URL = f"{MN_DNR_ARCGIS_REST_URL}/DNR_Aggregate_Resource_Mapping_Status_Web_Map_Services_MIL1/MapServer"
# Layer IDs for ARMP data
ARMP_SAND_GRAVEL_LAYER_ID = 0  # Sand & Gravel Potential
ARMP_CRUSHED_STONE_LAYER_ID = 1  # Crushed Stone
ARMP_QUARRY_FEATURES_LAYER_ID = 2  # Quarry features
MN_GEOLOGICAL_SURVEY_URL = "https://www.mngs.umn.edu/"
USGS_MINERAL_RESOURCE_URL = "https://mrdata.usgs.gov/"
BLM_GEOSPATIAL_HUB_URL = "https://gis.blm.gov/"

# Dataset-specific URLs
MN_ARMP_URL = "https://gisdata.mn.gov/dataset/geos-aggregate-resource-mn"
MN_PARCEL_DATA_URL = "https://gisdata.mn.gov/dataset/us-mn-state-metrogis-plan-parcels-open"
MN_MINERAL_LEASES_URL = "https://gisdata.mn.gov/dataset/geos-mn-mineral-leases"
MN_SCHOOL_TRUST_LANDS_URL = "https://gisdata.mn.gov/dataset/geos-school-trust-lands"
MN_PEAT_LEASES_URL = "https://gisdata.mn.gov/dataset/geos-mn-peat-leases"
USGS_MRDS_URL = "https://mrdata.usgs.gov/mrds/select.php?area=MN"
USGS_USMIN_URL = "https://mrdata.usgs.gov/usmin/"
BLM_MINERAL_OWNERSHIP_URL = "https://gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_SMA_SurfaceMgtAgency/MapServer"

class MNGeospatialScraper:
    """Class for scraping and processing Minnesota geospatial data."""
    
    def __init__(self):
        """Initialize the data scraper."""
        self.headers = {
            'User-Agent': 'GravelMineralChecker/1.0 (educational project; contact@example.com)'
        }
        # Dictionary to track downloaded and processed files
        self.data_inventory = {
            "mn_geospatial_commons": {},
            "mn_dnr": {},
            "mn_geological_survey": {},
            "usgs": {},
            "blm": {},
            "county_gis": {}
        }
        
    def _make_request(self, url: str, params: Dict = None, max_retries: int = 3, 
                     retry_delay: int = 2) -> Optional[requests.Response]:
        """
        Make an HTTP request with retry logic and error handling.
        
        Args:
            url: The URL to request
            params: Optional query parameters
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            Response object if successful, None otherwise
        """
        for attempt in range(max_retries):
            try:
                logger.info(f"Request attempt {attempt + 1}/{max_retries} for {url}")
                response = requests.get(
                    url, 
                    headers=self.headers,
                    params=params,
                    timeout=30  # Add timeout to prevent hanging
                )
                response.raise_for_status()
                return response
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed: {e}")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.info(f"Waiting {wait_time} seconds before retrying...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Failed to fetch {url} after {max_retries} attempts")
                    return None
    
    def _download_file(self, url: str, output_path: Path, 
                      force_download: bool = False) -> Optional[Path]:
        """
        Download a file from a URL to the specified path.
        
        Args:
            url: The URL to download from
            output_path: Path where the file should be saved
            force_download: Whether to download even if file exists
            
        Returns:
            Path to the downloaded file if successful, None otherwise
        """
        if output_path.exists() and not force_download:
            logger.info(f"File already exists at {output_path}, skipping download")
            return output_path
            
        try:
            logger.info(f"Downloading {url} to {output_path}")
            response = self._make_request(url)
            
            if not response:
                return None
                
            # Ensure parent directory exists
            output_path.parent.mkdir(exist_ok=True, parents=True)
            
            # Write content to file
            with open(output_path, 'wb') as f:
                f.write(response.content)
                
            logger.info(f"Successfully downloaded to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error downloading file: {e}")
            return None
    
    def _extract_zip(self, zip_path: Path, extract_dir: Path) -> Optional[Path]:
        """
        Extract a zip file to the specified directory.
        
        Args:
            zip_path: Path to the zip file
            extract_dir: Directory to extract to
            
        Returns:
            Path to the extraction directory if successful, None otherwise
        """
        try:
            logger.info(f"Extracting {zip_path} to {extract_dir}")
            
            # Ensure extract directory exists
            extract_dir.mkdir(exist_ok=True, parents=True)
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
                
            logger.info(f"Successfully extracted to {extract_dir}")
            return extract_dir
            
        except Exception as e:
            logger.error(f"Error extracting zip file: {e}")
            return None
    
    def _find_shapefile(self, directory: Path) -> Optional[Path]:
        """
        Find a .shp file in the given directory (recursively).
        
        Args:
            directory: Directory to search in
            
        Returns:
            Path to the first .shp file found, None if not found
        """
        try:
            for path in directory.rglob('*.shp'):
                return path
            return None
        except Exception as e:
            logger.error(f"Error finding shapefile: {e}")
            return None
    
    def _shapefile_to_geojson(self, shp_path: Path, output_path: Path) -> Optional[Path]:
        """
        Convert a shapefile to GeoJSON format.
        
        Args:
            shp_path: Path to the shapefile
            output_path: Path where the GeoJSON should be saved
            
        Returns:
            Path to the GeoJSON file if successful, None otherwise
        """
        try:
            logger.info(f"Converting {shp_path} to GeoJSON")
            
            # Read the shapefile
            gdf = gpd.read_file(shp_path)
            
            # Ensure the CRS is WGS84 (standard for GeoJSON)
            if gdf.crs != "EPSG:4326":
                gdf = gdf.to_crs("EPSG:4326")
            
            # Save as GeoJSON
            gdf.to_file(output_path, driver='GeoJSON')
            
            logger.info(f"Successfully converted to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error converting shapefile to GeoJSON: {e}")
            return None

    def fetch_mn_armp_data(self) -> Optional[Dict]:
        """
        Fetch Aggregate Resource Mapping Program (ARMP) data from MN DNR ArcGIS REST API.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching Minnesota ARMP data from ArcGIS REST API")
        
        # Create cache directory for ARMP data
        cache_dir = CACHE_DIR / 'mn_geospatial_commons' / 'armp'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # Dictionary to store all fetched layers
            armp_layers = {}
            layer_names = {
                ARMP_SAND_GRAVEL_LAYER_ID: "sand_gravel_potential",
                ARMP_CRUSHED_STONE_LAYER_ID: "crushed_stone",
                ARMP_QUARRY_FEATURES_LAYER_ID: "quarry_features"
            }
            
            # First, check if the MapServer is available
            response = self._make_request(f"{MN_DNR_ARMP_MAPSERVER_URL}?f=json")
            
            if not response:
                logger.warning("Failed to connect to ARMP MapServer")
                return None
                
            # Parse the JSON response
            mapserver_info = response.json()
            logger.info(f"Connected to ARMP MapServer: {mapserver_info.get('mapName', 'Unknown')}")
            
            # Fetch each layer
            total_features = 0
            for layer_id, layer_name in layer_names.items():
                try:
                    logger.info(f"Fetching ARMP layer: {layer_name} (ID: {layer_id})")
                    # Use pagination to handle large datasets
                    layer_url = f"{MN_DNR_ARMP_MAPSERVER_URL}/{layer_id}/query"
                    all_features = []
                    record_count = 0
                    max_record_count = 1000  # Default max records per request
                    offset = 0
                    
                    # First, get the layer info to check max record count
                    layer_info_url = f"{MN_DNR_ARMP_MAPSERVER_URL}/{layer_id}?f=json"
                    layer_info_response = self._make_request(layer_info_url)
                    
                    if layer_info_response:
                        try:
                            layer_info = layer_info_response.json()
                            if 'maxRecordCount' in layer_info:
                                max_record_count = layer_info['maxRecordCount']
                                logger.info(f"Layer {layer_name} has maxRecordCount of {max_record_count}")
                        except Exception as e:
                            logger.warning(f"Could not determine maxRecordCount for layer {layer_name}: {e}")
                    
                    # Fetch data in batches using pagination
                    while True:
                        params = {
                            "where": "1=1",  # Get all features
                            "outFields": "*",
                            "returnGeometry": "true",
                            "resultOffset": offset,
                            "resultRecordCount": max_record_count,
                            "f": "geojson"
                        }
                        
                        logger.info(f"Fetching {layer_name} features (offset: {offset}, limit: {max_record_count})")
                        layer_response = self._make_request(layer_url, params=params)
                    
                        if not layer_response:
                            logger.warning(f"Failed to fetch batch for {layer_name} layer at offset {offset}")
                            break
                        
                        # Parse the GeoJSON response
                        try:
                            geojson_data = layer_response.json()
                            batch_features = geojson_data.get('features', [])
                            batch_count = len(batch_features)
                            
                            if batch_count == 0:
                                # No more features to fetch
                                logger.info(f"No more features to fetch for {layer_name} layer")
                                break
                                
                            # Add features to our collection
                            all_features.extend(batch_features)
                            record_count += batch_count
                            logger.info(f"Retrieved {batch_count} features from {layer_name} layer (total: {record_count})")
                            
                            # Update offset for next batch
                            offset += batch_count
                            
                            # If we got fewer features than requested, we're done
                            if batch_count < max_record_count:
                                logger.info(f"Completed fetching all features for {layer_name} layer")
                                break
                                
                        except Exception as e:
                            logger.error(f"Error processing {layer_name} layer batch: {e}")
                            break
                        
                        # Add a small delay between requests to avoid overwhelming the server
                        time.sleep(0.5)
                    
                    # After all batches are processed for this layer
                    if all_features:
                        # Create a GeoJSON object with all features
                        layer_geojson = {
                            "type": "FeatureCollection",
                            "features": all_features
                        }
                        
                        # Save the layer to a file
                        layer_path = cache_dir / f"armp_{layer_name}.geojson"
                        with open(layer_path, 'w') as f:
                            json.dump(layer_geojson, f)
                            
                        # Store the layer data and update total feature count
                        total_features += record_count
                        armp_layers[layer_name] = {
                            "path": str(layer_path),
                            "feature_count": record_count
                        }
                        
                        logger.info(f"Completed processing {layer_name} layer with {record_count} features")
                    else:
                        logger.warning(f"No features found for {layer_name} layer")
                        
                except Exception as e:
                    logger.error(f"Error processing {layer_name} layer: {e}")
            
            if not armp_layers:
                logger.warning("No ARMP layers were successfully fetched")
                return None
                
            # Merge all layers into a single GeoJSON file
            merged_features = []
            for layer_name, layer_info in armp_layers.items():
                with open(layer_info["path"], 'r') as f:
                    layer_data = json.load(f)
                    # Add layer name as a property to each feature
                    for feature in layer_data.get('features', []):
                        if 'properties' not in feature:
                            feature['properties'] = {}
                        feature['properties']['layer_name'] = layer_name
                        merged_features.append(feature)
            
            # Create the merged GeoJSON
            merged_geojson = {
                "type": "FeatureCollection",
                "features": merged_features
            }
            
            # Save the merged GeoJSON
            geojson_path = PROCESSED_DIR / 'mn_armp.geojson'
            with open(geojson_path, 'w') as f:
                json.dump(merged_geojson, f)
                
            logger.info(f"Merged {len(merged_features)} features from {len(armp_layers)} ARMP layers")
            
            # Update data inventory
            self.data_inventory["mn_geospatial_commons"]["armp"] = {
                "source_url": MN_DNR_ARMP_MAPSERVER_URL,
                "rest_api": True,
                "layers": armp_layers,
                "geojson": str(geojson_path),
                "feature_count": total_features,
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_geospatial_commons"]["armp"]
            
        except Exception as e:
            logger.error(f"Error fetching ARMP data: {e}")
            return None

    def fetch_mn_parcel_data(self, county_name: str = None) -> Optional[Dict]:
        """
        Fetch compiled parcel data from MN Geospatial Commons.
        
        Args:
            county_name: Optional county name to filter by
            
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info(f"Fetching Minnesota parcel data{f' for {county_name}' if county_name else ''}")
        
        # Create cache directory for parcel data
        cache_dir = CACHE_DIR / 'mn_geospatial_commons' / 'parcels'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the dataset page to find download links
            response = self._make_request(MN_PARCEL_DATA_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile or FileGDB download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Filter by county if specified
                if county_name and county_name.lower() not in text.lower():
                    continue
                    
                # Look for shapefile or FileGDB downloads
                if href.endswith('.zip') and ('shape' in text or 'shp' in text or 'filegdb' in text):
                    download_links.append({
                        'url': href,
                        'text': text
                    })
            
            if not download_links:
                logger.warning(f"No parcel data download links found{f' for {county_name}' if county_name else ''}")
                return None
                
            # Download the first available file
            zip_url = download_links[0]['url']
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted parcel data")
                return None
                
            # Convert to GeoJSON
            county_suffix = f"_{county_name.lower().replace(' ', '_')}" if county_name else ""
            geojson_path = PROCESSED_DIR / f"mn_parcels{county_suffix}.geojson"
            geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
            
            if not geojson_path:
                return None
                
            # Update data inventory
            key = f"parcels{county_suffix}"
            self.data_inventory["mn_geospatial_commons"][key] = {
                "source_url": MN_PARCEL_DATA_URL,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_geospatial_commons"][key]
            
        except Exception as e:
            logger.error(f"Error fetching parcel data: {e}")
            return None

    def fetch_mn_mineral_leases(self) -> Optional[Dict]:
        """
        Fetch state mineral leases data from MN Geospatial Commons.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching Minnesota mineral leases data")
        
        # Create cache directory for mineral leases data
        cache_dir = CACHE_DIR / 'mn_geospatial_commons' / 'mineral_leases'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the dataset page to find download links
            response = self._make_request(MN_MINERAL_LEASES_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile downloads
                if href.endswith('.zip') and ('shape' in text or 'shp' in text):
                    download_links.append(href)
            
            if not download_links:
                logger.warning("No mineral leases shapefile download links found")
                return None
                
            # Download the first available shapefile
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted mineral leases data")
                return None
                
            # Convert to GeoJSON
            geojson_path = PROCESSED_DIR / 'mn_mineral_leases.geojson'
            geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
            
            if not geojson_path:
                return None
                
            # Update data inventory
            self.data_inventory["mn_geospatial_commons"]["mineral_leases"] = {
                "source_url": MN_MINERAL_LEASES_URL,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_geospatial_commons"]["mineral_leases"]
            
        except Exception as e:
            logger.error(f"Error fetching mineral leases data: {e}")
            return None

    def fetch_mn_school_trust_lands(self) -> Optional[Dict]:
        """
        Fetch school trust lands data from MN Geospatial Commons.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching Minnesota school trust lands data")
        
        # Create cache directory for school trust lands data
        cache_dir = CACHE_DIR / 'mn_geospatial_commons' / 'school_trust_lands'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the dataset page to find download links
            response = self._make_request(MN_SCHOOL_TRUST_LANDS_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile downloads
                if href.endswith('.zip') and ('shape' in text or 'shp' in text):
                    download_links.append(href)
            
            if not download_links:
                logger.warning("No school trust lands shapefile download links found")
                return None
                
            # Download the first available shapefile
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted school trust lands data")
                return None
                
            # Convert to GeoJSON
            geojson_path = PROCESSED_DIR / 'mn_school_trust_lands.geojson'
            geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
            
            if not geojson_path:
                return None
                
            # Update data inventory
            self.data_inventory["mn_geospatial_commons"]["school_trust_lands"] = {
                "source_url": MN_SCHOOL_TRUST_LANDS_URL,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_geospatial_commons"]["school_trust_lands"]
            
        except Exception as e:
            logger.error(f"Error fetching school trust lands data: {e}")
            return None
            
    def fetch_mn_peat_leases(self) -> Optional[Dict]:
        """
        Fetch state peat leases data from MN Geospatial Commons.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching Minnesota peat leases data")
        
        # Create cache directory for peat leases data
        cache_dir = CACHE_DIR / 'mn_geospatial_commons' / 'peat_leases'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the dataset page to find download links
            response = self._make_request(MN_PEAT_LEASES_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile downloads
                if href.endswith('.zip') and ('shape' in text or 'shp' in text):
                    download_links.append(href)
            
            if not download_links:
                logger.warning("No peat leases shapefile download links found")
                return None
                
            # Download the first available shapefile
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted peat leases data")
                return None
                
            # Convert to GeoJSON
            geojson_path = PROCESSED_DIR / 'mn_peat_leases.geojson'
            geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
            
            if not geojson_path:
                return None
                
            # Update data inventory
            self.data_inventory["mn_geospatial_commons"]["peat_leases"] = {
                "source_url": MN_PEAT_LEASES_URL,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_geospatial_commons"]["peat_leases"]
            
        except Exception as e:
            logger.error(f"Error fetching peat leases data: {e}")
            return None
            
    def fetch_mn_dnr_lease_sales_areas(self) -> Optional[Dict]:
        """
        Fetch lease sales areas data from MN DNR Lands & Minerals Division.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching Minnesota DNR lease sales areas data")
        
        # Create cache directory for lease sales areas data
        cache_dir = CACHE_DIR / 'mn_dnr' / 'lease_sales_areas'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the main lands & minerals page
            response = self._make_request(MN_DNR_LANDS_MINERALS_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find links to lease sales areas
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for links to lease sales areas
            lease_sales_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for lease sales links
                if 'lease' in text and 'sale' in text:
                    full_url = href if href.startswith('http') else urljoin(MN_DNR_LANDS_MINERALS_URL, href)
                    lease_sales_links.append(full_url)
            
            if not lease_sales_links:
                logger.warning("No lease sales areas links found")
                return None
                
            # Visit the first lease sales link to find downloadable data
            lease_sales_url = lease_sales_links[0]
            response = self._make_request(lease_sales_url)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile or map download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile or map downloads
                if href.endswith(('.zip', '.pdf', '.shp')) and ('map' in text or 'data' in text or 'gis' in text):
                    full_url = href if href.startswith('http') else urljoin(lease_sales_url, href)
                    download_links.append({
                        'url': full_url,
                        'text': text,
                        'type': 'shapefile' if href.endswith(('.zip', '.shp')) else 'pdf'
                    })
            
            if not download_links:
                logger.warning("No lease sales areas download links found")
                return None
                
            # Prioritize shapefile downloads over PDFs
            shapefile_links = [link for link in download_links if link['type'] == 'shapefile']
            download_link = shapefile_links[0] if shapefile_links else download_links[0]
            
            # Handle different file types
            if download_link['type'] == 'shapefile':
                # Download the shapefile
                zip_url = download_link['url']
                zip_filename = zip_url.split('/')[-1]
                zip_path = cache_dir / zip_filename
                
                downloaded_path = self._download_file(zip_url, zip_path)
                
                if not downloaded_path:
                    return None
                    
                # Extract the zip file
                extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
                extracted_path = self._extract_zip(downloaded_path, extract_dir)
                
                if not extracted_path:
                    return None
                    
                # Find the shapefile
                shp_path = self._find_shapefile(extracted_path)
                
                if not shp_path:
                    logger.warning("No shapefile found in the extracted lease sales areas data")
                    return None
                    
                # Convert to GeoJSON
                geojson_path = PROCESSED_DIR / 'mn_dnr_lease_sales_areas.geojson'
                geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
                
                if not geojson_path:
                    return None
                    
                # Update data inventory
                self.data_inventory["mn_dnr"]["lease_sales_areas"] = {
                    "source_url": lease_sales_url,
                    "download_url": zip_url,
                    "local_zip": str(zip_path),
                    "local_shp": str(shp_path),
                    "geojson": str(geojson_path),
                    "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                return self.data_inventory["mn_dnr"]["lease_sales_areas"]
                
            else:  # PDF or other format
                # Just download the file for reference
                file_url = download_link['url']
                file_filename = file_url.split('/')[-1]
                file_path = cache_dir / file_filename
                
                downloaded_path = self._download_file(file_url, file_path)
                
                if not downloaded_path:
                    return None
                    
                # Update data inventory
                self.data_inventory["mn_dnr"]["lease_sales_areas"] = {
                    "source_url": lease_sales_url,
                    "download_url": file_url,
                    "local_file": str(file_path),
                    "file_type": download_link['type'],
                    "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                logger.warning("Downloaded lease sales areas data as PDF, not as GIS data")
                return self.data_inventory["mn_dnr"]["lease_sales_areas"]
            
        except Exception as e:
            logger.error(f"Error fetching lease sales areas data: {e}")
            return None
            
    def fetch_usgs_mrds_data(self) -> Optional[Dict]:
        """
        Fetch Mineral Resource Data System (MRDS) data from USGS for Minnesota.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching USGS MRDS data for Minnesota")
        
        # Create cache directory for USGS MRDS data
        cache_dir = CACHE_DIR / 'usgs' / 'mrds'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the MRDS page for Minnesota
            response = self._make_request(USGS_MRDS_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for CSV or shapefile download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for CSV or shapefile downloads
                if href.endswith(('.csv', '.zip', '.shp')) and ('download' in text or 'data' in text):
                    full_url = href if href.startswith('http') else urljoin(USGS_MRDS_URL, href)
                    download_links.append({
                        'url': full_url,
                        'text': text,
                        'type': 'shapefile' if href.endswith(('.zip', '.shp')) else 'csv'
                    })
            
            if not download_links:
                logger.warning("No USGS MRDS download links found")
                return None
                
            # Prioritize shapefile downloads over CSVs
            shapefile_links = [link for link in download_links if link['type'] == 'shapefile']
            download_link = shapefile_links[0] if shapefile_links else download_links[0]
            
            # Handle different file types
            if download_link['type'] == 'shapefile':
                # Download the shapefile
                zip_url = download_link['url']
                zip_filename = zip_url.split('/')[-1]
                zip_path = cache_dir / zip_filename
                
                downloaded_path = self._download_file(zip_url, zip_path)
                
                if not downloaded_path:
                    return None
                    
                # Extract the zip file
                extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
                extracted_path = self._extract_zip(downloaded_path, extract_dir)
                
                if not extracted_path:
                    return None
                    
                # Find the shapefile
                shp_path = self._find_shapefile(extracted_path)
                
                if not shp_path:
                    logger.warning("No shapefile found in the extracted USGS MRDS data")
                    return None
                    
                # Convert to GeoJSON
                geojson_path = PROCESSED_DIR / 'usgs_mrds_mn.geojson'
                geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
                
                if not geojson_path:
                    return None
                    
                # Update data inventory
                self.data_inventory["usgs"]["mrds"] = {
                    "source_url": USGS_MRDS_URL,
                    "download_url": zip_url,
                    "local_zip": str(zip_path),
                    "local_shp": str(shp_path),
                    "geojson": str(geojson_path),
                    "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                return self.data_inventory["usgs"]["mrds"]
                
            else:  # CSV format
                # Download the CSV file
                csv_url = download_link['url']
                csv_filename = csv_url.split('/')[-1]
                csv_path = cache_dir / csv_filename
                
                downloaded_path = self._download_file(csv_url, csv_path)
                
                if not downloaded_path:
                    return None
                    
                # Convert CSV to GeoJSON (assuming it has lat/lon columns)
                try:
                    # Read the CSV file
                    df = pd.read_csv(csv_path)
                    
                    # Check if it has lat/lon columns
                    lat_col = next((col for col in df.columns if 'lat' in col.lower()), None)
                    lon_col = next((col for col in df.columns if 'lon' in col.lower()), None)
                    
                    if lat_col and lon_col:
                        # Create a GeoDataFrame
                        gdf = gpd.GeoDataFrame(
                            df, 
                            geometry=gpd.points_from_xy(df[lon_col], df[lat_col]),
                            crs="EPSG:4326"
                        )
                        
                        # Save as GeoJSON
                        geojson_path = PROCESSED_DIR / 'usgs_mrds_mn.geojson'
                        gdf.to_file(geojson_path, driver='GeoJSON')
                        
                        # Update data inventory
                        self.data_inventory["usgs"]["mrds"] = {
                            "source_url": USGS_MRDS_URL,
                            "download_url": csv_url,
                            "local_csv": str(csv_path),
                            "geojson": str(geojson_path),
                            "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                        }
                        
                        return self.data_inventory["usgs"]["mrds"]
                    else:
                        logger.warning("CSV file does not have latitude/longitude columns")
                        return None
                        
                except Exception as e:
                    logger.error(f"Error converting CSV to GeoJSON: {e}")
                    return None
            
        except Exception as e:
            logger.error(f"Error fetching USGS MRDS data: {e}")
            return None
            
    def fetch_usgs_usmin_data(self) -> Optional[Dict]:
        """
        Fetch USMIN deposit data from USGS for Minnesota.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching USGS USMIN data for Minnesota")
        
        # Create cache directory for USGS USMIN data
        cache_dir = CACHE_DIR / 'usgs' / 'usmin'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the USMIN page
            response = self._make_request(USGS_USMIN_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for downloads related to Minnesota
                if ('minnesota' in text or 'mn' in text) and ('download' in text or 'data' in text):
                    full_url = href if href.startswith('http') else urljoin(USGS_USMIN_URL, href)
                    download_links.append(full_url)
            
            if not download_links:
                logger.warning("No Minnesota-specific USMIN download links found, trying general downloads")
                
                # Look for general download links
                for link in soup.find_all('a'):
                    href = link.get('href', '')
                    text = link.text.lower() if link.text else ''
                    
                    # Look for general download links
                    if ('download' in text or 'data' in text) and href.endswith(('.zip', '.shp', '.gdb')):
                        full_url = href if href.startswith('http') else urljoin(USGS_USMIN_URL, href)
                        download_links.append(full_url)
            
            if not download_links:
                logger.warning("No USGS USMIN download links found")
                return None
                
            # Download the first available file
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted USGS USMIN data")
                return None
                
            # Convert to GeoJSON
            geojson_path = PROCESSED_DIR / 'usgs_usmin_mn.geojson'
            
            # Read the shapefile
            gdf = gpd.read_file(shp_path)
            
            # Filter to Minnesota if possible
            state_col = next((col for col in gdf.columns if 'state' in col.lower()), None)
            if state_col and 'minnesota' in gdf[state_col].str.lower().unique():
                gdf = gdf[gdf[state_col].str.lower() == 'minnesota']
                logger.info(f"Filtered to {len(gdf)} Minnesota records")
            
            # Ensure the CRS is WGS84 (standard for GeoJSON)
            if gdf.crs != "EPSG:4326":
                gdf = gdf.to_crs("EPSG:4326")
            
            # Save as GeoJSON
            gdf.to_file(geojson_path, driver='GeoJSON')
            
            # Update data inventory
            self.data_inventory["usgs"]["usmin"] = {
                "source_url": USGS_USMIN_URL,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "record_count": len(gdf),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["usgs"]["usmin"]
            
        except Exception as e:
            logger.error(f"Error fetching USGS USMIN data: {e}")
            return None
            
    def fetch_blm_mineral_ownership(self) -> Optional[Dict]:
        """
        Fetch federal mineral ownership data from BLM for Minnesota.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching BLM mineral ownership data for Minnesota")
        
        # Create cache directory for BLM data
        cache_dir = CACHE_DIR / 'blm' / 'mineral_ownership'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # BLM data is often available through ArcGIS REST services
            # Construct a query URL for Minnesota data
            query_url = f"{BLM_MINERAL_OWNERSHIP_URL}/query"
            
            # Parameters for the query
            params = {
                'where': "STATE_NAME = 'Minnesota'",  # Filter to Minnesota
                'outFields': '*',  # Get all fields
                'returnGeometry': 'true',
                'f': 'geojson'  # Request GeoJSON format directly
            }
            
            # Make the request
            response = self._make_request(query_url, params=params)
            
            if not response:
                return None
                
            # Save the GeoJSON response
            geojson_path = PROCESSED_DIR / 'blm_mineral_ownership_mn.geojson'
            
            with open(geojson_path, 'w') as f:
                f.write(response.text)
                
            # Update data inventory
            self.data_inventory["blm"]["mineral_ownership"] = {
                "source_url": BLM_MINERAL_OWNERSHIP_URL,
                "query_url": query_url,
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["blm"]["mineral_ownership"]
            
        except Exception as e:
            logger.error(f"Error fetching BLM mineral ownership data: {e}")
            return None
            
    def fetch_blm_mining_claims(self) -> Optional[Dict]:
        """
        Fetch federal mining claims data from BLM for Minnesota.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching BLM mining claims data for Minnesota")
        
        # Create cache directory for BLM mining claims data
        cache_dir = CACHE_DIR / 'blm' / 'mining_claims'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the BLM Geospatial Hub page
            response = self._make_request(BLM_GEOSPATIAL_HUB_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find links to mining claims data
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for links to mining claims data
            mining_claims_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for mining claims links
                if ('mining' in text and 'claim' in text) or 'mlrs' in text:
                    full_url = href if href.startswith('http') else urljoin(BLM_GEOSPATIAL_HUB_URL, href)
                    mining_claims_links.append(full_url)
            
            if not mining_claims_links:
                logger.warning("No mining claims links found")
                return None
                
            # Visit the first mining claims link to find downloadable data
            mining_claims_url = mining_claims_links[0]
            response = self._make_request(mining_claims_url)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile or data download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile or data downloads
                if href.endswith(('.zip', '.shp', '.gdb')) and ('download' in text or 'data' in text):
                    full_url = href if href.startswith('http') else urljoin(mining_claims_url, href)
                    download_links.append(full_url)
            
            if not download_links:
                logger.warning("No mining claims download links found")
                return None
                
            # Download the first available file
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted mining claims data")
                return None
                
            # Convert to GeoJSON
            geojson_path = PROCESSED_DIR / 'blm_mining_claims_mn.geojson'
            
            # Read the shapefile
            gdf = gpd.read_file(shp_path)
            
            # Filter to Minnesota if possible
            state_col = next((col for col in gdf.columns if 'state' in col.lower()), None)
            if state_col and 'minnesota' in gdf[state_col].str.lower().unique():
                gdf = gdf[gdf[state_col].str.lower() == 'minnesota']
                logger.info(f"Filtered to {len(gdf)} Minnesota records")
            
            # Ensure the CRS is WGS84 (standard for GeoJSON)
            if gdf.crs != "EPSG:4326":
                gdf = gdf.to_crs("EPSG:4326")
            
            # Save as GeoJSON
            gdf.to_file(geojson_path, driver='GeoJSON')
            
            # Update data inventory
            self.data_inventory["blm"]["mining_claims"] = {
                "source_url": mining_claims_url,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "record_count": len(gdf),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["blm"]["mining_claims"]
            
        except Exception as e:
            logger.error(f"Error fetching BLM mining claims data: {e}")
            return None
            
    def fetch_county_parcel_data(self, county_name: str) -> Optional[Dict]:
        """
        Fetch parcel data from a specific Minnesota county GIS portal.
        
        Args:
            county_name: Name of the county to fetch data for
            
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info(f"Fetching parcel data for {county_name} County, Minnesota")
        
        # Create cache directory for county data
        cache_dir = CACHE_DIR / 'county_gis' / county_name.lower().replace(' ', '_')
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        # Dictionary of known Minnesota county GIS portals
        county_gis_urls = {
            'hennepin': 'https://gis.hennepin.us/publicgis/rest/services/HennepinData/PROPERTY/MapServer',
            'st. louis': 'https://www.stlouiscountymn.gov/gis',
            'ramsey': 'https://maps.co.ramsey.mn.us/publicgis/rest/services',
            'dakota': 'https://gis.co.dakota.mn.us/arcgis/rest/services',
            'anoka': 'https://gis.anokacountymn.gov/arcgis/rest/services',
            # Add more counties as needed
        }
        
        # Normalize county name for lookup
        county_key = county_name.lower()
        
        if county_key not in county_gis_urls:
            logger.warning(f"No GIS URL found for {county_name} County")
            return None
            
        county_url = county_gis_urls[county_key]
        
        try:
            # First, check if this county is available in the MN Geospatial Commons
            # This is preferred as it's more standardized
            commons_result = self.fetch_mn_parcel_data(county_name)
            
            if commons_result:
                logger.info(f"Successfully fetched {county_name} County parcel data from MN Geospatial Commons")
                return commons_result
                
            # If not available in the commons, try the county's own GIS portal
            logger.info(f"Attempting to fetch {county_name} County parcel data from county GIS portal")
            
            # For ArcGIS REST services
            if 'rest/services' in county_url:
                # Try to find the parcel or property layer
                query_url = f"{county_url}/query"
                
                # Parameters for the query
                params = {
                    'where': '1=1',  # Get all features
                    'outFields': '*',  # Get all fields
                    'returnGeometry': 'true',
                    'f': 'geojson'  # Request GeoJSON format directly
                }
                
                # Make the request
                response = self._make_request(query_url, params=params)
                
                if not response:
                    return None
                    
                # Save the GeoJSON response
                geojson_path = PROCESSED_DIR / f"county_{county_key}_parcels.geojson"
                
                with open(geojson_path, 'w') as f:
                    f.write(response.text)
                    
                # Update data inventory
                self.data_inventory["county_gis"][county_key] = {
                    "source_url": county_url,
                    "query_url": query_url,
                    "geojson": str(geojson_path),
                    "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                return self.data_inventory["county_gis"][county_key]
                
            # For regular websites, we need to scrape for download links
            else:
                response = self._make_request(county_url)
                
                if not response:
                    return None
                    
                # Parse the HTML to find download links
                soup = BeautifulSoup(response.text, 'lxml')
                
                # Look for shapefile or data download links
                download_links = []
                for link in soup.find_all('a'):
                    href = link.get('href', '')
                    text = link.text.lower() if link.text else ''
                    
                    # Look for parcel or property data downloads
                    if href.endswith(('.zip', '.shp', '.gdb')) and ('parcel' in text or 'property' in text):
                        full_url = href if href.startswith('http') else urljoin(county_url, href)
                        download_links.append(full_url)
                
                if not download_links:
                    logger.warning(f"No parcel data download links found for {county_name} County")
                    return None
                    
                # Download the first available file
                zip_url = download_links[0]
                zip_filename = zip_url.split('/')[-1]
                zip_path = cache_dir / zip_filename
                
                downloaded_path = self._download_file(zip_url, zip_path)
                
                if not downloaded_path:
                    return None
                    
                # Extract the zip file
                extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
                extracted_path = self._extract_zip(downloaded_path, extract_dir)
                
                if not extracted_path:
                    return None
                    
                # Find the shapefile
                shp_path = self._find_shapefile(extracted_path)
                
                if not shp_path:
                    logger.warning(f"No shapefile found in the extracted {county_name} County parcel data")
                    return None
                    
                # Convert to GeoJSON
                geojson_path = PROCESSED_DIR / f"county_{county_key}_parcels.geojson"
                geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
                
                if not geojson_path:
                    return None
                    
                # Update data inventory
                self.data_inventory["county_gis"][county_key] = {
                    "source_url": county_url,
                    "download_url": zip_url,
                    "local_zip": str(zip_path),
                    "local_shp": str(shp_path),
                    "geojson": str(geojson_path),
                    "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                return self.data_inventory["county_gis"][county_key]
            
        except Exception as e:
            logger.error(f"Error fetching {county_name} County parcel data: {e}")
            return None
            
    def fetch_mn_geological_survey_data(self, county_name: str = None) -> Optional[Dict]:
        """
        Fetch geological data from Minnesota Geological Survey.
        
        Args:
            county_name: Optional county name to filter by
            
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info(f"Fetching Minnesota Geological Survey data{f' for {county_name}' if county_name else ''}")
        
        # Create cache directory for MGS data
        cache_dir = CACHE_DIR / 'mn_geological_survey'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the MGS page
            response = self._make_request(MN_GEOLOGICAL_SURVEY_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find links to county geologic atlases or surficial geology
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for links to geological data
            geo_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Filter by county if specified
                if county_name and county_name.lower() not in text.lower():
                    continue
                    
                # Look for geological data links
                if ('geologic' in text or 'atlas' in text or 'surficial' in text) and ('download' in text or 'data' in text):
                    full_url = href if href.startswith('http') else urljoin(MN_GEOLOGICAL_SURVEY_URL, href)
                    geo_links.append({
                        'url': full_url,
                        'text': text
                    })
            
            if not geo_links:
                logger.warning(f"No geological data links found{f' for {county_name}' if county_name else ''}")
                return None
                
            # Visit the first geological data link to find downloadable data
            geo_url = geo_links[0]['url']
            response = self._make_request(geo_url)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile or data download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile or data downloads
                if href.endswith(('.zip', '.shp', '.gdb')) and ('download' in text or 'data' in text or 'gis' in text):
                    full_url = href if href.startswith('http') else urljoin(geo_url, href)
                    download_links.append(full_url)
            
            if not download_links:
                logger.warning(f"No geological data download links found{f' for {county_name}' if county_name else ''}")
                return None
                
            # Download the first available file
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning(f"No shapefile found in the extracted geological data{f' for {county_name}' if county_name else ''}")
                return None
                
            # Convert to GeoJSON
            county_suffix = f"_{county_name.lower().replace(' ', '_')}" if county_name else ""
            geojson_path = PROCESSED_DIR / f"mn_geological_survey{county_suffix}.geojson"
            geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
            
            if not geojson_path:
                return None
                
            # Update data inventory
            key = f"geological_survey{county_suffix}"
            self.data_inventory["mn_geological_survey"][key] = {
                "source_url": geo_url,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_geological_survey"][key]
            
        except Exception as e:
            logger.error(f"Error fetching geological survey data{f' for {county_name}' if county_name else ''}: {e}")
            return None
            
    def fetch_school_trust_land_viewer_data(self) -> Optional[Dict]:
        """
        Fetch data from the School Trust Land Viewer via ArcGIS REST endpoint.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching School Trust Land Viewer data via ArcGIS REST endpoint")
        
        # Create cache directory for School Trust Land Viewer data
        cache_dir = CACHE_DIR / 'mn_dnr' / 'school_trust_land_viewer'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # The School Trust Land Viewer is an ArcGIS application
            # We'll query the REST endpoint directly
            rest_url = "https://services.arcgis.com/e6iZGzG07rG8nZnj/arcgis/rest/services/School_Trust_Land_Viewer/FeatureServer/0/query"
            
            # Parameters for the query
            params = {
                'where': '1=1',  # Get all features
                'outFields': '*',  # Get all fields
                'returnGeometry': 'true',
                'f': 'geojson'  # Request GeoJSON format directly
            }
            
            # Make the request
            response = self._make_request(rest_url, params=params)
            
            if not response:
                return None
                
            # Save the GeoJSON response
            geojson_path = PROCESSED_DIR / "mn_school_trust_land_viewer.geojson"
            
            with open(geojson_path, 'w') as f:
                f.write(response.text)
                
            # Update data inventory
            self.data_inventory["mn_dnr"]["school_trust_land_viewer"] = {
                "source_url": "https://www.dnr.state.mn.us/maps/compass/school-trust-land-viewer.html",
                "rest_url": rest_url,
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_dnr"]["school_trust_land_viewer"]
            
        except Exception as e:
            logger.error(f"Error fetching School Trust Land Viewer data: {e}")
            return None
            
    def fetch_peat_resource_maps(self) -> Optional[Dict]:
        """
        Fetch peat resource maps from MN DNR.
        
        Returns:
            Dictionary with metadata about the processed data if successful, None otherwise
        """
        logger.info("Fetching peat resource maps from MN DNR")
        
        # Create cache directory for peat resource maps
        cache_dir = CACHE_DIR / 'mn_dnr' / 'peat_resources'
        cache_dir.mkdir(exist_ok=True, parents=True)
        
        try:
            # First, get the peat resources page
            response = self._make_request(MN_DNR_PEAT_URL)
            
            if not response:
                return None
                
            # Parse the HTML to find links to peat resource maps
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for links to peat resource maps
            peat_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for peat resource map links
                if 'peat' in text and ('map' in text or 'gis' in text or 'data' in text):
                    full_url = href if href.startswith('http') else urljoin(MN_DNR_PEAT_URL, href)
                    peat_links.append(full_url)
            
            if not peat_links:
                logger.warning("No peat resource map links found")
                return None
                
            # Visit the first peat resource map link to find downloadable data
            peat_url = peat_links[0]
            response = self._make_request(peat_url)
            
            if not response:
                return None
                
            # Parse the HTML to find download links
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Look for shapefile or data download links
            download_links = []
            for link in soup.find_all('a'):
                href = link.get('href', '')
                text = link.text.lower() if link.text else ''
                
                # Look for shapefile or data downloads
                if href.endswith(('.zip', '.shp', '.gdb')) and ('download' in text or 'data' in text or 'gis' in text):
                    full_url = href if href.startswith('http') else urljoin(peat_url, href)
                    download_links.append(full_url)
            
            if not download_links:
                logger.warning("No peat resource map download links found")
                return None
                
            # Download the first available file
            zip_url = download_links[0]
            zip_filename = zip_url.split('/')[-1]
            zip_path = cache_dir / zip_filename
            
            downloaded_path = self._download_file(zip_url, zip_path)
            
            if not downloaded_path:
                return None
                
            # Extract the zip file
            extract_dir = cache_dir / 'extracted' / zip_filename.replace('.zip', '')
            extracted_path = self._extract_zip(downloaded_path, extract_dir)
            
            if not extracted_path:
                return None
                
            # Find the shapefile
            shp_path = self._find_shapefile(extracted_path)
            
            if not shp_path:
                logger.warning("No shapefile found in the extracted peat resource map data")
                return None
                
            # Convert to GeoJSON
            geojson_path = PROCESSED_DIR / "mn_peat_resources.geojson"
            geojson_path = self._shapefile_to_geojson(shp_path, geojson_path)
            
            if not geojson_path:
                return None
                
            # Update data inventory
            self.data_inventory["mn_dnr"]["peat_resources"] = {
                "source_url": peat_url,
                "download_url": zip_url,
                "local_zip": str(zip_path),
                "local_shp": str(shp_path),
                "geojson": str(geojson_path),
                "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            return self.data_inventory["mn_dnr"]["peat_resources"]
            
        except Exception as e:
            logger.error(f"Error fetching peat resource maps: {e}")
            return None
            
    def update_all_datasets(self, counties: List[str] = None) -> Dict:
        """
        Run all fetch methods to update all datasets.
        
        Args:
            counties: Optional list of county names to fetch data for. If None, will use a default list.
            
        Returns:
            Dictionary with metadata about all processed data
        """
        logger.info("Updating all Minnesota geospatial datasets")
        
        # Default list of important Minnesota counties for mineral rights
        default_counties = [
            "St. Louis", "Itasca", "Koochiching", "Lake", "Cook", 
            "Aitkin", "Carlton", "Pine", "Kanabec", "Mille Lacs"
        ]
        
        counties_to_process = counties if counties else default_counties
        
        # Create a results dictionary to track success/failure of each dataset
        results = {
            "mn_geospatial_commons": {},
            "mn_dnr": {},
            "mn_geological_survey": {},
            "usgs": {},
            "blm": {},
            "county_gis": {}
        }
        
        # Minnesota Geospatial Commons datasets
        try:
            # ARMP data
            armp_result = self.fetch_mn_armp_data()
            results["mn_geospatial_commons"]["armp"] = "Success" if armp_result else "Failed"
            
            # Mineral leases
            leases_result = self.fetch_mn_mineral_leases()
            results["mn_geospatial_commons"]["mineral_leases"] = "Success" if leases_result else "Failed"
            
            # School trust lands
            trust_lands_result = self.fetch_mn_school_trust_lands()
            results["mn_geospatial_commons"]["school_trust_lands"] = "Success" if trust_lands_result else "Failed"
            
            # Peat leases
            peat_leases_result = self.fetch_mn_peat_leases()
            results["mn_geospatial_commons"]["peat_leases"] = "Success" if peat_leases_result else "Failed"
            
            # Parcel data for each county
            for county in counties_to_process:
                parcel_result = self.fetch_mn_parcel_data(county)
                results["mn_geospatial_commons"][f"parcels_{county.lower().replace(' ', '_')}"] = "Success" if parcel_result else "Failed"
        except Exception as e:
            logger.error(f"Error updating MN Geospatial Commons datasets: {e}")
        
        # Minnesota DNR datasets
        try:
            # Lease sales areas
            lease_sales_result = self.fetch_mn_dnr_lease_sales_areas()
            results["mn_dnr"]["lease_sales_areas"] = "Success" if lease_sales_result else "Failed"
            
            # School Trust Land Viewer
            school_trust_viewer_result = self.fetch_school_trust_land_viewer_data()
            results["mn_dnr"]["school_trust_land_viewer"] = "Success" if school_trust_viewer_result else "Failed"
            
            # Peat resource maps
            peat_maps_result = self.fetch_peat_resource_maps()
            results["mn_dnr"]["peat_resources"] = "Success" if peat_maps_result else "Failed"
        except Exception as e:
            logger.error(f"Error updating MN DNR datasets: {e}")
        
        # Minnesota Geological Survey datasets
        try:
            # Statewide geological data
            geo_result = self.fetch_mn_geological_survey_data()
            results["mn_geological_survey"]["statewide"] = "Success" if geo_result else "Failed"
            
            # County-specific geological data
            for county in counties_to_process:
                county_geo_result = self.fetch_mn_geological_survey_data(county)
                results["mn_geological_survey"][f"county_{county.lower().replace(' ', '_')}"] = "Success" if county_geo_result else "Failed"
        except Exception as e:
            logger.error(f"Error updating MN Geological Survey datasets: {e}")
        
        # USGS datasets
        try:
            # MRDS data
            mrds_result = self.fetch_usgs_mrds_data()
            results["usgs"]["mrds"] = "Success" if mrds_result else "Failed"
            
            # USMIN data
            usmin_result = self.fetch_usgs_usmin_data()
            results["usgs"]["usmin"] = "Success" if usmin_result else "Failed"
        except Exception as e:
            logger.error(f"Error updating USGS datasets: {e}")
        
        # BLM datasets
        try:
            # Mineral ownership
            mineral_ownership_result = self.fetch_blm_mineral_ownership()
            results["blm"]["mineral_ownership"] = "Success" if mineral_ownership_result else "Failed"
            
            # Mining claims
            mining_claims_result = self.fetch_blm_mining_claims()
            results["blm"]["mining_claims"] = "Success" if mining_claims_result else "Failed"
        except Exception as e:
            logger.error(f"Error updating BLM datasets: {e}")
        
        # County GIS datasets
        try:
            # County-specific parcel data from county GIS portals
            for county in counties_to_process:
                county_result = self.fetch_county_parcel_data(county)
                results["county_gis"][county.lower().replace(' ', '_')] = "Success" if county_result else "Failed"
        except Exception as e:
            logger.error(f"Error updating county GIS datasets: {e}")
        
        # Save the data inventory to a JSON file
        inventory_path = PROCESSED_DIR / "data_inventory.json"
        with open(inventory_path, 'w') as f:
            json.dump(self.data_inventory, f, indent=2)
            
        logger.info(f"Data inventory saved to {inventory_path}")
        
        # Return the results
        return results
        
    def merge_all_mineral_datasets(self) -> Optional[str]:
        """
        Merge all mineral-related datasets into a single comprehensive GeoJSON file.
        
        Returns:
            Path to the merged GeoJSON file if successful, None otherwise
        """
        logger.info("Merging all mineral-related datasets")
        
        try:
            # List of datasets to merge
            datasets = []
            
            # Add ARMP data if available
            if "armp" in self.data_inventory["mn_geospatial_commons"]:
                armp_path = self.data_inventory["mn_geospatial_commons"]["armp"].get("geojson")
                if armp_path and os.path.exists(armp_path):
                    armp_gdf = gpd.read_file(armp_path)
                    armp_gdf['source'] = 'MN ARMP'
                    datasets.append(armp_gdf)
            
            # Add mineral leases if available
            if "mineral_leases" in self.data_inventory["mn_geospatial_commons"]:
                leases_path = self.data_inventory["mn_geospatial_commons"]["mineral_leases"].get("geojson")
                if leases_path and os.path.exists(leases_path):
                    leases_gdf = gpd.read_file(leases_path)
                    leases_gdf['source'] = 'MN Mineral Leases'
                    datasets.append(leases_gdf)
            
            # Add USGS MRDS data if available
            if "mrds" in self.data_inventory["usgs"]:
                mrds_path = self.data_inventory["usgs"]["mrds"].get("geojson")
                if mrds_path and os.path.exists(mrds_path):
                    mrds_gdf = gpd.read_file(mrds_path)
                    mrds_gdf['source'] = 'USGS MRDS'
                    datasets.append(mrds_gdf)
            
            # Add USGS USMIN data if available
            if "usmin" in self.data_inventory["usgs"]:
                usmin_path = self.data_inventory["usgs"]["usmin"].get("geojson")
                if usmin_path and os.path.exists(usmin_path):
                    usmin_gdf = gpd.read_file(usmin_path)
                    usmin_gdf['source'] = 'USGS USMIN'
                    datasets.append(usmin_gdf)
            
            # Add BLM mineral ownership if available
            if "mineral_ownership" in self.data_inventory["blm"]:
                blm_path = self.data_inventory["blm"]["mineral_ownership"].get("geojson")
                if blm_path and os.path.exists(blm_path):
                    blm_gdf = gpd.read_file(blm_path)
                    blm_gdf['source'] = 'BLM Mineral Ownership'
                    datasets.append(blm_gdf)
            
            # Add BLM mining claims if available
            if "mining_claims" in self.data_inventory["blm"]:
                claims_path = self.data_inventory["blm"]["mining_claims"].get("geojson")
                if claims_path and os.path.exists(claims_path):
                    claims_gdf = gpd.read_file(claims_path)
                    claims_gdf['source'] = 'BLM Mining Claims'
                    datasets.append(claims_gdf)
            
            # If no datasets were found, return None
            if not datasets:
                logger.warning("No datasets found to merge")
                return None
            
            # Merge all datasets
            merged_gdf = pd.concat(datasets, ignore_index=True)
            
            # Ensure the CRS is WGS84 (standard for GeoJSON)
            if merged_gdf.crs != "EPSG:4326":
                merged_gdf = merged_gdf.to_crs("EPSG:4326")
            
            # Save the merged dataset
            merged_path = PROCESSED_DIR / "mn_all_mineral_data.geojson"
            merged_gdf.to_file(merged_path, driver='GeoJSON')
            
            logger.info(f"Merged {len(datasets)} datasets with {len(merged_gdf)} total features")
            
            return str(merged_path)
            
        except Exception as e:
            logger.error(f"Error merging mineral datasets: {e}")
            return None


# Main execution code
if __name__ == "__main__":
    import argparse
    import os

    # Set up argument parser
    parser = argparse.ArgumentParser(description="Minnesota Geospatial Data Scraper")
    parser.add_argument("--update-all", action="store_true", help="Update all datasets")
    parser.add_argument("--merge", action="store_true", help="Merge all mineral datasets")
    parser.add_argument("--counties", nargs="+", help="List of counties to fetch data for")
    parser.add_argument("--dataset", choices=[
        'armp', 'parcels', 'mineral_leases', 'school_trust_lands', 'peat_leases',
        'lease_sales_areas', 'school_trust_land_viewer', 'peat_resources',
        'geological_survey', 'mrds', 'usmin', 'mineral_ownership', 'mining_claims'
    ], help="Specific dataset to update")
    parser.add_argument("--county", help="Specific county to fetch data for (used with --dataset=parcels)")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Create the scraper
    scraper = MNGeospatialScraper()
    
    # Create necessary directories
    CACHE_DIR.mkdir(exist_ok=True, parents=True)
    PROCESSED_DIR.mkdir(exist_ok=True, parents=True)
    
    # Load existing inventory if available
    inventory_path = PROCESSED_DIR / "data_inventory.json"
    if inventory_path.exists():
        try:
            with open(inventory_path, 'r') as f:
                scraper.data_inventory = json.load(f)
            logger.info(f"Loaded existing data inventory from {inventory_path}")
        except Exception as e:
            logger.warning(f"Error loading existing data inventory: {e}")
    
    # Process command line arguments
    if args.update_all:
        # Update all datasets
        counties = args.counties if args.counties else ["St. Louis", "Itasca", "Hennepin", "Ramsey", "Dakota", "Anoka"]
        results = scraper.update_all_datasets(counties)
        print("Update Results:")
        for category, datasets in results.items():
            print(f"\n{category.upper()}:")
            for dataset, status in datasets.items():
                print(f"  {dataset}: {status}")
    
    elif args.merge:
        # Merge all mineral datasets
        merged_path = scraper.merge_all_mineral_datasets()
        if merged_path:
            print(f"\nSuccessfully merged datasets to: {merged_path}")
        else:
            print("\nFailed to merge datasets")
    
    elif args.dataset:
        # Update a specific dataset
        result = None
        
        if args.dataset == 'armp':
            result = scraper.fetch_mn_armp_data()
        elif args.dataset == 'parcels':
            if not args.county:
                print("Error: --county is required when --dataset=parcels")
                sys.exit(1)
            result = scraper.fetch_mn_parcel_data(args.county)
        elif args.dataset == 'mineral_leases':
            result = scraper.fetch_mn_mineral_leases()
        elif args.dataset == 'school_trust_lands':
            result = scraper.fetch_mn_school_trust_lands()
        elif args.dataset == 'peat_leases':
            result = scraper.fetch_mn_peat_leases()
        elif args.dataset == 'lease_sales_areas':
            result = scraper.fetch_mn_dnr_lease_sales_areas()
        elif args.dataset == 'school_trust_land_viewer':
            result = scraper.fetch_school_trust_land_viewer_data()
        elif args.dataset == 'peat_resources':
            result = scraper.fetch_peat_resource_maps()
        elif args.dataset == 'geological_survey':
            result = scraper.fetch_mn_geological_survey_data(args.county)
        elif args.dataset == 'mrds':
            result = scraper.fetch_usgs_mrds_data()
        elif args.dataset == 'usmin':
            result = scraper.fetch_usgs_usmin_data()
        elif args.dataset == 'mineral_ownership':
            result = scraper.fetch_blm_mineral_ownership()
        elif args.dataset == 'mining_claims':
            result = scraper.fetch_blm_mining_claims()
        
        if result:
            print(f"\nSuccessfully updated {args.dataset}")
            print(f"GeoJSON file: {result.get('geojson')}")
        else:
            print(f"\nFailed to update {args.dataset}")
    
    else:
        # No arguments provided, show help
        parser.print_help()
        print("\nExample usage:")
        print("  python mn_geospatial_scraper.py --update-all")
        print("  python mn_geospatial_scraper.py --dataset armp")
        print("  python mn_geospatial_scraper.py --dataset parcels --county 'St. Louis'")
        print("  python mn_geospatial_scraper.py --merge")
        print("\nAvailable datasets:")
        print("  armp - Aggregate Resource Mapping Program")
        print("  parcels - County parcel data (requires --county)")
        print("  mineral_leases - State mineral leases")
        print("  school_trust_lands - School trust lands")
        print("  peat_leases - State peat leases")
        print("  lease_sales_areas - Lease sales areas from MN DNR")
        print("  school_trust_land_viewer - School Trust Land Viewer data")
        print("  peat_resources - Peat resource maps")
        print("  geological_survey - Minnesota Geological Survey data")
        print("  mrds - USGS Mineral Resource Data System")
        print("  usmin - USGS USMIN Deposit Data")
        print("  mineral_ownership - BLM Federal Mineral Ownership")
        print("  mining_claims - BLM Mining Claims")
