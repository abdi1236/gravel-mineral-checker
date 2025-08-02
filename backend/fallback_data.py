"""
Fallback data generator for the mineral checker application.
This module provides sample mineral data when the scraper fails to fetch real data.
"""

import json
import random
from pathlib import Path
from typing import Dict, List, Any

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directory for fallback data
FALLBACK_DIR = BASE_DIR / 'data' / 'fallback'
FALLBACK_DIR.mkdir(exist_ok=True, parents=True)

# Processed data directory
PROCESSED_DIR = BASE_DIR / 'data' / 'processed'
PROCESSED_DIR.mkdir(exist_ok=True, parents=True)

def generate_fallback_mineral_data(county_name: str = None) -> Dict[str, Any]:
    """
    Generate fallback mineral data in GeoJSON format.
    
    Args:
        county_name: Optional county name to generate data for
    
    Returns:
        Dictionary with GeoJSON data
    """
    # Define county coordinates (approximate centers)
    county_coords = {
        "Hennepin": [-93.2650, 45.0000],
        "Ramsey": [-93.0900, 45.0154],
        "Dakota": [-93.0000, 44.6706],
        "Anoka": [-93.2119, 45.2733],
        "St. Louis": [-92.5632, 47.5847],
        "Itasca": [-93.6305, 47.4919]
    }
    
    # Use provided county or random selection
    if county_name and county_name in county_coords:
        counties = [county_name]
    elif county_name:
        # If specified county not found, use default
        counties = ["Hennepin"]
    else:
        # Use all counties
        counties = list(county_coords.keys())
    
    # Resource types with colors
    resource_types = [
        {"name": "sand", "color": "#FFD700"},
        {"name": "gravel", "color": "#A0522D"},
        {"name": "rock", "color": "#708090"},
        {"name": "limestone", "color": "#F5F5DC"},
        {"name": "clay", "color": "#D2691E"},
        {"name": "peat", "color": "#8B4513"}
    ]
    
    # Create GeoJSON structure
    geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    # Generate features for each county
    feature_id = 1
    for county in counties:
        base_coords = county_coords.get(county, [-93.2650, 45.0000])  # Default to Hennepin if not found
        
        # Generate 3-5 features per county
        num_features = random.randint(3, 5)
        
        for i in range(num_features):
            # Randomly select resource type
            resource = random.choice(resource_types)
            
            # Randomly decide if it's a point or polygon
            is_point = random.choice([True, False])
            
            if is_point:
                # Generate point with small random offset
                point_coords = [
                    base_coords[0] + random.uniform(-0.1, 0.1),
                    base_coords[1] + random.uniform(-0.1, 0.1)
                ]
                
                geometry = {
                    "type": "Point",
                    "coordinates": point_coords
                }
            else:
                # Generate polygon (simple square) with random offset
                center_x = base_coords[0] + random.uniform(-0.1, 0.1)
                center_y = base_coords[1] + random.uniform(-0.1, 0.1)
                size = random.uniform(0.01, 0.03)
                
                polygon_coords = [
                    [
                        [center_x - size, center_y - size],
                        [center_x + size, center_y - size],
                        [center_x + size, center_y + size],
                        [center_x - size, center_y + size],
                        [center_x - size, center_y - size]
                    ]
                ]
                
                geometry = {
                    "type": "Polygon",
                    "coordinates": polygon_coords
                }
            
            # Create feature properties
            properties = {
                "id": feature_id,
                "name": f"Sample {resource['name'].title()} Deposit {feature_id}",
                "county": county,
                "resource_type": resource["name"],
                "status": random.choice(["active", "inactive", "pending"]),
                "owner": f"Sample Mining Co. {random.randint(1, 100)}",
                "permit_id": f"PERMIT-{random.randint(10000, 99999)}",
                "annual_production": f"{random.randint(1000, 50000)} tons"
            }
            
            # Add feature to collection
            geojson["features"].append({
                "type": "Feature",
                "geometry": geometry,
                "properties": properties
            })
            
            feature_id += 1
    
    return geojson

def save_fallback_data(county_name: str = None) -> str:
    """
    Generate and save fallback mineral data.
    
    Args:
        county_name: Optional county name to generate data for
    
    Returns:
        Path to the saved GeoJSON file
    """
    geojson_data = generate_fallback_mineral_data(county_name)
    
    # Save to fallback directory
    if county_name:
        output_path = FALLBACK_DIR / f"fallback_mineral_data_{county_name.lower().replace(' ', '_')}.geojson"
    else:
        output_path = FALLBACK_DIR / "fallback_mineral_data.geojson"
    
    with open(output_path, 'w') as f:
        json.dump(geojson_data, f, indent=2)
    
    # Also save to processed directory as merged_mineral_data.geojson if it doesn't exist
    merged_path = PROCESSED_DIR / "merged_mineral_data.geojson"
    if not merged_path.exists():
        with open(merged_path, 'w') as f:
            json.dump(geojson_data, f, indent=2)
    
    return str(output_path)

def generate_fallback_data(output_path=None):
    """
    Generate fallback data and save it to the specified path.
    This is the main function called by other modules.
    
    Args:
        output_path: Path where to save the fallback data
        
    Returns:
        Path to the saved file
    """
    geojson_data = generate_fallback_mineral_data()
    
    if output_path is None:
        # Default to the processed directory
        output_path = PROCESSED_DIR / "merged_mineral_data.geojson"
    else:
        output_path = Path(output_path)
    
    # Ensure parent directory exists
    output_path.parent.mkdir(exist_ok=True, parents=True)
    
    # Save the data
    with open(output_path, 'w') as f:
        json.dump(geojson_data, f, indent=2)
    
    return str(output_path)

if __name__ == "__main__":
    # Generate fallback data for all counties
    output_path = save_fallback_data()
    print(f"Generated fallback mineral data: {output_path}")
    
    # Also save a copy to the processed directory
    merged_path = PROCESSED_DIR / "merged_mineral_data.geojson"
    print(f"Fallback data also saved to: {merged_path}")
