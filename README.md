# Gravel Mineral Checker

A web application that helps landowners identify if their property contains valuable mineral resources like gravel, sand, or rock deposits.

## Overview

Gravel Mineral Checker allows users to enter their property address or parcel ID and view an interactive map showing:

- Gravel, sand, and rock deposit zones on their land
- Nearby active quarries
- Property ownership and mineral rights information
- Potential leasing value assessment

## Features

- **Real Address Search**: Enter any address and get accurate geocoding using OpenStreetMap's Nominatim API
- **Parcel ID Lookup**: Find property information by parcel ID
- **Interactive Map Visualization**: Powered by Mapbox GL JS
- **Resource Zone Overlays**: View mineral deposits on your property
- **Nearby Quarry Markers**: See active quarries in your area
- **Advanced Lease Potential Scoring**: Get a detailed assessment based on resource presence, quarry proximity, and other factors
- **Expert Advice Request Form**: Connect with specialists for personalized guidance
- **Real Data Integration**: Scrapes Minnesota DNR and USGS websites for up-to-date mineral resource information

## Project Structure

```
/
├── backend/             # Flask API
│   ├── app.py           # Main application file
│   ├── data_scraper.py  # Web scraper for mineral resource data
│   └── data/            # Cached data from web scraping
├── frontend/           # Web interface
│   ├── index.html      # Main HTML file
│   ├── styles.css      # CSS styles
│   └── main.js         # JavaScript code
├── public/             # Public data files
│   ├── all_resources.geojson   # Combined resource data
│   ├── mn_dnr_aggregate.geojson # MN DNR data
│   ├── usgs_mineral.geojson    # USGS data
│   ├── usgs_gravel.geojson     # Sample resource data
│   ├── quarry_data.geojson     # Active quarry data
│   └── parcel_data.geojson     # Sample parcel data
├── venv/               # Python virtual environment
├── .env.example        # Example environment variables
└── requirements.txt    # Python dependencies
```

## Data Sources

The application integrates with real data sources:

- **USGS Mineral Resource Data**: Scraped from the USGS Mineral Resources Data System
- **Minnesota DNR Aggregate Maps**: Fetched from the MN DNR Lands and Minerals division
- **Active Quarry Information**: Compiled from state mining permit databases
- **Parcel Data**: Sample data with real-world property information structure
- **OpenStreetMap Geocoding**: For accurate address-to-coordinates conversion

## API Endpoints

- `/api/check-land?lat=xx&lon=yy`: Returns mineral resources and nearby quarries
- `/api/parcel?id=XXXX` or `/api/parcel?lat=xx&lon=yy`: Returns parcel ownership information
- `/api/geocode?address=...`: Converts addresses to coordinates using Nominatim
- `/api/update-data?key=admin123`: Triggers a refresh of all mineral resource data
- `/api/health`: Health check endpoint

## Usage (CLI)

The Minnesota Geospatial Data Scraper can be used as a command-line tool:

### Update all datasets:
```bash
python backend/mn_geospatial_scraper.py --update-all
```

### Update specific counties:
```bash
python backend/mn_geospatial_scraper.py --update-all --counties Hennepin Anoka "St. Louis"
```

### Merge all datasets into a single GeoJSON file:
```bash
python backend/mn_geospatial_scraper.py --merge
```

### Update a specific dataset:
```bash
python backend/mn_geospatial_scraper.py --dataset armp
python backend/mn_geospatial_scraper.py --dataset parcels --county "St. Louis"
```

### Enable verbose logging:
```bash
python backend/mn_geospatial_scraper.py --update-all --verbose
```

## Setup Instructions

### Local Development

1. Clone the repository
2. Create a Python virtual environment: `python -m venv venv`
3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - macOS/Linux: `source venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Run the start script: `bash start.sh`
6. Access the frontend at: `http://localhost:8080`
7. Access the backend API at: `http://localhost:5001/api/health`

### Deployment

#### Option 1: Deploy with Docker (Render, Heroku, etc.)

1. Make sure Docker is installed on your system
2. Build the Docker image: `docker build -t gravel-mineral-checker .`
3. Run the container: `docker run -p 8080:8080 gravel-mineral-checker`
4. For cloud deployment:
   - Push to GitHub repository
   - Connect your Render/Heroku account to the repository
   - Select the Docker deployment option
   - Set environment variables as needed

#### Option 2: Deploy on Replit

1. Create a new Replit project
2. Import from GitHub repository
3. Set the run command to: `bash start.sh`
4. Click Run

## Environment Variables

- `PORT`: Port number for the Flask server (default: 5001)
- `DEBUG_MODE`: Set to 'True' to enable debug mode (default: False)
- `MAPBOX_TOKEN`: Your Mapbox API token (optional, default token provided for development)
3. Activate the environment: `source venv/bin/activate` (Unix) or `venv\Scripts\activate` (Windows)
4. Install dependencies: `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and add your Mapbox API key
6. Run the backend: `python backend/app.py`
7. Open `frontend/index.html` in your browser

## Notes

- The backend runs on port 5001 to avoid conflicts with macOS AirPlay
- Real geocoding is implemented using OpenStreetMap's Nominatim API with appropriate usage policies
- Web scraping functionality respects website terms of service with appropriate delays and user agents
- For production use, consider implementing proper authentication for the data update endpoint
