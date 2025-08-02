"""
Configuration settings for the mineral checker backend.
Centralizes all configuration variables in one place.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Debug mode
DEBUG_MODE = os.getenv('DEBUG', 'True').lower() == 'true'

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directory
DATA_DIR = BASE_DIR / 'backend' / 'data' / 'processed'
DATA_DIR.mkdir(exist_ok=True, parents=True)

# Path to the merged mineral data file
MINERAL_DATA_PATH = DATA_DIR / 'merged_mineral_data.geojson'

# API configuration
API_HOST = os.getenv('API_HOST', '0.0.0.0')
API_PORT = int(os.getenv('API_PORT', 5001))

# County list for Minnesota
COUNTIES = [
    "Aitkin", "Anoka", "Becker", "Beltrami", "Benton", 
    "Big Stone", "Blue Earth", "Brown", "Carlton", "Carver", 
    "Cass", "Chippewa", "Chisago", "Clay", "Clearwater", 
    "Cook", "Cottonwood", "Crow Wing", "Dakota", "Dodge", 
    "Douglas", "Faribault", "Fillmore", "Freeborn", "Goodhue", 
    "Grant", "Hennepin", "Houston", "Hubbard", "Isanti", 
    "Itasca", "Jackson", "Kanabec", "Kandiyohi", "Kittson", 
    "Koochiching", "Lac qui Parle", "Lake", "Lake of the Woods", "Le Sueur", 
    "Lincoln", "Lyon", "Mahnomen", "Marshall", "Martin", 
    "McLeod", "Meeker", "Mille Lacs", "Morrison", "Mower", 
    "Murray", "Nicollet", "Nobles", "Norman", "Olmsted", 
    "Otter Tail", "Pennington", "Pine", "Pipestone", "Polk", 
    "Pope", "Ramsey", "Red Lake", "Redwood", "Renville", 
    "Rice", "Rock", "Roseau", "Scott", "Sherburne", 
    "Sibley", "St. Louis", "Stearns", "Steele", "Stevens", 
    "Swift", "Todd", "Traverse", "Wabasha", "Wadena", 
    "Waseca", "Washington", "Watonwan", "Wilkin", "Winona", 
    "Wright", "Yellow Medicine"
]

# Default counties to use for testing/development
DEFAULT_COUNTIES = ["Hennepin", "Ramsey", "St. Louis", "Itasca", "Dakota", "Anoka"]

# Scraper configuration
SCRAPER_MAX_RETRIES = 3
SCRAPER_RETRY_DELAY = 2
SCRAPER_TIMEOUT = 30

# URLs for data sources
MN_GEOSPATIAL_COMMONS_URL = "https://gisdata.mn.gov/"
MN_DNR_LANDS_MINERALS_URL = "https://www.dnr.state.mn.us/lands_minerals/"
USGS_MINERAL_RESOURCE_URL = "https://mrdata.usgs.gov/"
