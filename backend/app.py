from flask import Flask, request, jsonify
from flask_cors import CORS
import geopandas as gpd
from shapely.geometry import Point, shape
import os
from dotenv import load_dotenv
import json
import requests
import time
import random
from pathlib import Path
import logging
import sys
from mn_geospatial_scraper import MNGeospatialScraper as DataScraper
from fallback_data import save_fallback_data
from config import BASE_DIR, DATA_DIR, MINERAL_DATA_PATH, DEBUG_MODE

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Define paths to data files
BASE_DIR = Path(__file__).resolve().parent.parent
# Update path to point to backend/data/processed where the files actually exist
DATA_DIR = Path(__file__).resolve().parent / 'data' / 'processed'
GRAVEL_DATA_PATH = DATA_DIR / 'all_resources.geojson'
MINERAL_DATA_PATH = DATA_DIR / 'merged_mineral_data.geojson'
PARCEL_DATA_PATH = DATA_DIR / 'parcel_data.geojson'
QUARRY_DATA_PATH = DATA_DIR / 'quarry_data.geojson'

# Also define the original data dir for backward compatibility
ORIG_DATA_DIR = BASE_DIR / 'data' / 'processed'

# Create data directory if it doesn't exist
DATA_DIR.mkdir(exist_ok=True, parents=True)

# Import the data scrapers
sys.path.append(str(BASE_DIR))

# Sample data for development (will be replaced with actual data)
SAMPLE_GRAVEL_DATA = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "id": 1,
                "resource_type": "gravel",
                "name": "Sample Gravel Deposit 1",
                "notes": "High quality construction gravel"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [-93.2, 44.9],
                    [-93.1, 44.9],
                    [-93.1, 45.0],
                    [-93.2, 45.0],
                    [-93.2, 44.9]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": 2,
                "resource_type": "sand",
                "name": "Sample Sand Deposit 1",
                "notes": "Fine grain sand suitable for concrete"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [-93.3, 45.1],
                    [-93.2, 45.1],
                    [-93.2, 45.2],
                    [-93.3, 45.2],
                    [-93.3, 45.1]
                ]]
            }
        }
    ]
}

SAMPLE_QUARRY_DATA = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "id": 1,
                "name": "ABC Quarry",
                "type": "gravel",
                "status": "active"
            },
            "geometry": {
                "type": "Point",
                "coordinates": [-93.15, 44.95]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": 2,
                "name": "XYZ Sand Pit",
                "type": "sand",
                "status": "active"
            },
            "geometry": {
                "type": "Point",
                "coordinates": [-93.25, 45.15]
            }
        }
    ]
}

# Create sample data files if they don't exist
if not (BASE_DIR / 'public/usgs_gravel.geojson').exists():
    with open(BASE_DIR / 'public/usgs_gravel.geojson', 'w') as f:
        json.dump(SAMPLE_GRAVEL_DATA, f)

if not (BASE_DIR / 'public/quarry_data.geojson').exists():
    with open(BASE_DIR / 'public/quarry_data.geojson', 'w') as f:
        json.dump(SAMPLE_QUARRY_DATA, f)

def load_geojson_data(file_path):
    """Load GeoJSON data into a GeoDataFrame"""
    try:
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return gpd.GeoDataFrame()
        
        # Try to read directly from file
        try:
            return gpd.read_file(file_path)
        except Exception as e:
            # If that fails, try loading as JSON first
            print(f"Trying alternative loading method for {file_path}")
            with open(file_path, 'r') as f:
                geojson_data = json.load(f)
            
            # Convert to GeoDataFrame
            if 'features' in geojson_data:
                features = geojson_data['features']
                if features:
                    # Create empty GeoDataFrame
                    gdf = gpd.GeoDataFrame()
                    
                    # Extract geometries and properties
                    geometries = []
                    properties_list = []
                    
                    for feature in features:
                        if 'geometry' in feature and 'properties' in feature:
                            try:
                                geom = shape(feature['geometry'])
                                geometries.append(geom)
                                properties_list.append(feature['properties'])
                            except Exception as shape_error:
                                print(f"Error converting shape: {shape_error}")
                    
                    if geometries:
                        gdf = gpd.GeoDataFrame(properties_list, geometry=geometries, crs="EPSG:4326")
                    
                    return gdf
            
            print(f"Could not convert GeoJSON to GeoDataFrame")
            return gpd.GeoDataFrame()
    except Exception as e:
        print(f"Error loading data from {file_path}: {e}")
        return gpd.GeoDataFrame()

@app.route('/api/update-data', methods=['GET'])
def update_data():
    """Update all data sources"""
    try:
        # Check for API key (simple security)
        api_key = request.args.get('key')
        expected_key = os.getenv('ADMIN_API_KEY', 'admin123')  # Default for development
        
        if api_key != expected_key:
            return jsonify({'success': False, 'error': 'Invalid API key'}), 403
        
        # Create and run data scraper
        scraper = DataScraper()
        result = scraper.update_all_datasets()
        
        return jsonify({'success': True, 'message': 'Data update initiated', 'details': result})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/update-mn-data', methods=['GET'])
def update_mn_data():
    """Update Minnesota geospatial datasets"""
    try:
        # Check for API key (simple security)
        api_key = request.args.get('key')
        expected_key = os.getenv('ADMIN_API_KEY', 'admin123')  # Default for development
        
        if api_key != expected_key:
            return jsonify({'success': False, 'error': 'Invalid API key'}), 403
        
        # Get optional parameters
        counties = request.args.get('counties')
        if counties:
            counties = counties.split(',')
        else:
            counties = ["St. Louis", "Itasca", "Hennepin", "Ramsey", "Dakota", "Anoka"]
        
        # Create and run Minnesota geospatial scraper
        scraper = DataScraper()
        results = scraper.update_all_datasets(counties)
        
        return jsonify({
            'success': True, 
            'message': 'Minnesota data update completed', 
            'results': results
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/check-land', methods=['GET'])
def check_land():
    """Check if a point overlaps with gravel/sand zones and find nearby quarries"""
    try:
        # Get coordinates from query parameters
        lat = float(request.args.get('lat'))
        lon = float(request.args.get('lon'))
        
        # Create a point from the coordinates
        user_point = Point(lon, lat)
        
        # Check if all_resources.geojson exists, if not, create it by merging available data
        all_resources_path = BASE_DIR / 'public/all_resources.geojson'
        if not all_resources_path.exists():
            # Try to merge existing data
            scraper = DataScraper()
            scraper.merge_resource_data()
        
        # Load resource data
        resources_gdf = load_geojson_data(GRAVEL_DATA_PATH)
        quarries_gdf = load_geojson_data(QUARRY_DATA_PATH)
        
        # Check for overlaps with resource zones
        if not resources_gdf.empty:
            # Convert to the same CRS if needed
            if resources_gdf.crs and resources_gdf.crs != 'EPSG:4326':
                resources_gdf = resources_gdf.to_crs('EPSG:4326')
            
            # Find overlapping resources
            # First try contains() for exact overlaps
            overlaps = resources_gdf[resources_gdf.geometry.contains(user_point)]
            
            # If no exact overlaps, try with a small buffer (100m)
            if overlaps.empty:
                buffer_degrees = 0.001  # Approximately 100m
                buffered_point = user_point.buffer(buffer_degrees)
                overlaps = resources_gdf[resources_gdf.geometry.intersects(buffered_point)]
            
            resource_matches = overlaps.to_dict('records') if not overlaps.empty else []
        else:
            resource_matches = []
        
        # Find nearby quarries (within 25km)
        nearby_quarries = []
        if not quarries_gdf.empty:
            # Convert to the same CRS if needed
            if quarries_gdf.crs and quarries_gdf.crs != 'EPSG:4326':
                quarries_gdf = quarries_gdf.to_crs('EPSG:4326')
            
            # Create a buffer around the point (approximately 25km)
            buffer_degrees = 0.25  # Rough approximation, about 25km at mid-latitudes
            for _, quarry in quarries_gdf.iterrows():
                quarry_point = Point(quarry.geometry.x, quarry.geometry.y)
                distance = user_point.distance(quarry_point)
                if distance < buffer_degrees:
                    nearby_quarries.append({
                        'id': quarry['id'] if 'id' in quarry else None,
                        'name': quarry['name'] if 'name' in quarry else 'Unknown',
                        'type': quarry['type'] if 'type' in quarry else 'Unknown',
                        'status': quarry['status'] if 'status' in quarry else 'Unknown',
                        'distance_km': round(distance * 111, 2),  # Rough conversion to km
                        'coordinates': [quarry.geometry.x, quarry.geometry.y]
                    })
        
        # Calculate a more sophisticated lease potential score (0-100)
        lease_potential = 0
        
        # Factor 1: Resource presence (up to 40 points)
        if resource_matches:
            # More points for higher value resources
            resource_types = [r.get('resource_type', '').lower() for r in resource_matches]
            resource_value = 0
            
            if 'gravel' in resource_types:
                resource_value += 15
            if 'sand' in resource_types:
                resource_value += 10
            if 'rock' in resource_types or 'limestone' in resource_types or 'granite' in resource_types:
                resource_value += 20
                
            lease_potential += min(40, resource_value)
        
        # Factor 2: Proximity to active quarries (up to 40 points)
        if nearby_quarries:
            # Higher score for closer quarries
            distances = [q['distance_km'] for q in nearby_quarries]
            closest_distance = min(distances)
            
            # Closer quarries mean higher potential (inverse relationship)
            if closest_distance < 5:
                proximity_score = 40
            elif closest_distance < 10:
                proximity_score = 30
            elif closest_distance < 15:
                proximity_score = 20
            elif closest_distance < 20:
                proximity_score = 10
            else:
                proximity_score = 5
                
            lease_potential += proximity_score
        
        # Factor 3: Number of nearby quarries (up to 20 points)
        quarry_count = len(nearby_quarries)
        if quarry_count >= 3:
            lease_potential += 20
        elif quarry_count == 2:
            lease_potential += 15
        elif quarry_count == 1:
            lease_potential += 10
        
        # Ensure score is between 0-100
        lease_potential = min(100, max(0, lease_potential))
        
        # Determine rating based on score
        if lease_potential > 70:
            rating = 'High'
            notes = 'Your property shows strong potential for mineral leasing based on resource presence and nearby active operations.'
        elif lease_potential > 40:
            rating = 'Medium'
            notes = 'Your property shows moderate potential for mineral leasing. Further investigation is recommended.'
        else:
            rating = 'Low'
            notes = 'Based on available data, your property shows limited potential for mineral leasing, but a professional assessment is recommended.'
        
        return jsonify({
            'success': True,
            'location': {'lat': lat, 'lon': lon},
            'resource_matches': resource_matches,
            'nearby_quarries': nearby_quarries,
            'lease_potential': {
                'score': lease_potential,
                'rating': rating,
                'notes': notes
            }
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/parcel', methods=['GET'])
def get_parcel_info():
    """Get parcel information by ID or coordinates"""
    try:
        parcel_id = request.args.get('id')
        lat = request.args.get('lat')
        lon = request.args.get('lon')
        
        # Load parcel data
        parcels_gdf = load_geojson_data(PARCEL_DATA_PATH)
        
        # Case 1: Search by parcel ID
        if parcel_id:
            if not parcels_gdf.empty:
                parcel = parcels_gdf[parcels_gdf['parcel_id'] == parcel_id]
                
                if not parcel.empty:
                    parcel_data = parcel.iloc[0].to_dict()
                    
                    # Remove geometry from response
                    if 'geometry' in parcel_data:
                        del parcel_data['geometry']
                    
                    return jsonify({
                        'success': True,
                        'parcel_data': parcel_data
                    })
        
        # Case 2: Search by coordinates
        elif lat and lon:
            try:
                lat = float(lat)
                lon = float(lon)
                user_point = Point(lon, lat)
                
                if not parcels_gdf.empty:
                    # Convert to the same CRS if needed
                    if parcels_gdf.crs and parcels_gdf.crs != 'EPSG:4326':
                        parcels_gdf = parcels_gdf.to_crs('EPSG:4326')
                    
                    # Find parcels that contain the point
                    containing_parcels = parcels_gdf[parcels_gdf.geometry.contains(user_point)]
                    
                    if not containing_parcels.empty:
                        parcel_data = containing_parcels.iloc[0].to_dict()
                        
                        # Remove geometry from response
                        if 'geometry' in parcel_data:
                            del parcel_data['geometry']
                        
                        return jsonify({
                            'success': True,
                            'parcel_data': parcel_data
                        })
            except (ValueError, TypeError) as e:
                return jsonify({'success': False, 'error': f'Invalid coordinates: {str(e)}'}), 400
        
        else:
            return jsonify({'success': False, 'error': 'Either parcel ID or coordinates (lat/lon) are required'}), 400
        
        # If not found, return sample data based on the search method
        if parcel_id:
            sample_id = parcel_id
        else:
            # Generate a sample ID based on coordinates
            sample_id = f"P-{int(float(lat) * 100)}-{int(float(lon) * 100)}"
        
        county = "Hennepin County"
        # If coordinates are provided, try to get county name from reverse geocoding
        if lat and lon:
            try:
                # Use Nominatim geocoding service (OpenStreetMap) for reverse geocoding
                headers = {
                    'User-Agent': 'GravelMineralChecker/1.0 (educational project)'
                }
                
                reverse_url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
                response = requests.get(reverse_url, headers=headers)
                
                if response.status_code == 200:
                    location_data = response.json()
                    if 'address' in location_data and 'county' in location_data['address']:
                        county = location_data['address']['county']
                
                # Add a small delay to respect Nominatim usage policy
                time.sleep(1)
            except Exception as e:
                print(f"Error in reverse geocoding: {e}")
        
        return jsonify({
            'success': True,
            'parcel_data': {
                'parcel_id': sample_id,
                'owner': 'Property Owner',
                'county': county,
                'acreage': round(random.uniform(5.0, 50.0), 1),  # Random acreage between 5 and 50
                'mineral_rights': random.choice(['Owner', 'Split', 'Leased']),
                'surface_rights': 'Owner',
                'address': '123 Sample St, Sample City, MN',
                'zoning': random.choice(['Agricultural', 'Rural Residential', 'Industrial']),
                'notes': 'This is sample parcel data. For accurate information, please contact your county assessor\'s office.'
            }
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/geocode', methods=['GET'])
def geocode_address():
    """Convert an address to coordinates using Nominatim geocoding service"""
    try:
        address = request.args.get('address')
        if not address:
            return jsonify({'success': False, 'error': 'Address is required'}), 400
        
        # Use Nominatim geocoding service (OpenStreetMap)
        # Add a custom user agent to comply with Nominatim usage policy
        headers = {
            'User-Agent': 'GravelMineralChecker/1.0 (educational project)'
        }
        
        # Add Minnesota to the search if not already specified
        if 'minnesota' not in address.lower() and 'mn' not in address.lower().split():
            search_address = f"{address}, Minnesota, USA"
        else:
            search_address = address
            
        # Make request to Nominatim API
        encoded_address = requests.utils.quote(search_address)
        geocode_url = f"https://nominatim.openstreetmap.org/search?q={encoded_address}&format=json&limit=1"
        response = requests.get(geocode_url, headers=headers)
        
        if response.status_code != 200:
            return jsonify({'success': False, 'error': f'Geocoding service error: {response.status_code}'}), 400
        
        results = response.json()
        
        if not results:
            return jsonify({'success': False, 'error': 'Address not found'}), 404
        
        # Extract coordinates from the first result
        location = results[0]
        lat = float(location['lat'])
        lon = float(location['lon'])
        display_name = location['display_name']
        
        # Add a small delay to respect Nominatim usage policy (1 request per second)
        time.sleep(1)
        
        return jsonify({
            'success': True,
            'address': display_name,
            'coordinates': {
                'lat': lat,
                'lon': lon
            }
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/minerals', methods=['GET'])
def get_mineral_data():
    """Return mineral data from the merged GeoJSON file"""
    try:
        # Check if mineral data file exists
        if not MINERAL_DATA_PATH.exists():
            logger.info(f"Mineral data file not found at {MINERAL_DATA_PATH}, attempting to generate")
            try:
                # Try to generate data with scraper
                scraper = DataScraper()
                scraper.update_all_data()
                
                # If still not exists, use fallback data
                if not MINERAL_DATA_PATH.exists():
                    logger.warning("Failed to generate data with scraper, using fallback data")
                    save_fallback_data()
                    
                    if not MINERAL_DATA_PATH.exists():
                        return jsonify({
                            'success': False, 
                            'message': "We're updating our data. Please try again later."
                        }), 503
            except Exception as scraper_error:
                logger.error(f"Error running scraper: {scraper_error}")
                # Generate fallback data
                save_fallback_data()
                
                if not MINERAL_DATA_PATH.exists():
                    return jsonify({
                        'success': False, 
                        'message': "We're updating our data. Please try again later."
                    }), 503
        
        # Read the mineral data file
        with open(MINERAL_DATA_PATH, 'r') as f:
            data = json.load(f)
            
        # Log data stats in debug mode
        if DEBUG_MODE:
            logger.info(f"Loaded mineral data with {len(data.get('features', []))} features")
        
        # Filter by county if specified
        county = request.args.get('county')
        if county:
            filtered_features = []
            for feature in data['features']:
                if 'properties' in feature:
                    # Check for county property (case insensitive)
                    feature_county = None
                    for key in feature['properties']:
                        if key.lower() == 'county':
                            feature_county = feature['properties'][key]
                            break
                    
                    if feature_county and county.lower() in feature_county.lower():
                        filtered_features.append(feature)
            
            data['features'] = filtered_features
            
            if DEBUG_MODE:
                logger.info(f"Filtered to {len(filtered_features)} features for county '{county}'")
        
        return jsonify(data)
    except Exception as e:
        logger.error(f"Error serving mineral data: {e}")
        return jsonify({
            'success': False, 
            'message': "We're having trouble retrieving the mineral data. Please try again later.",
            'error': str(e) if DEBUG_MODE else None
        }), 500

@app.route('/api/datasets', methods=['GET'])
def get_available_datasets():
    """Return a list of available datasets with metadata"""
    try:
        inventory_path = DATA_DIR / 'data_inventory.json'
        
        if not inventory_path.exists():
            return jsonify({'success': False, 'error': 'Data inventory not found'}), 404
        
        with open(inventory_path, 'r') as f:
            inventory = json.load(f)
        
        return jsonify({
            'success': True,
            'datasets': inventory
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint to verify API is running"""
    return jsonify({
        'status': 'ok',
        'message': 'API is running',
        'version': '1.0.0'
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    print(f"Starting Flask app with debug={DEBUG_MODE} on port {port}")
    app.run(debug=False, host='0.0.0.0', port=port)
