#!/bin/bash
# Start script for Gravel Mineral Checker
# Runs the data scraper and then starts the Flask server

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directories
PROJECT_ROOT="$(pwd)"
BACKEND_DIR="${PROJECT_ROOT}/backend"
DATA_DIR="${BACKEND_DIR}/data/processed"

# Create data directory if it doesn't exist
mkdir -p "$DATA_DIR"

echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}Starting Gravel Mineral Checker${NC}"
echo -e "${BLUE}======================================${NC}"

# Run the scraper to generate or update data
echo -e "${YELLOW}Running data scraper...${NC}"
cd "$BACKEND_DIR"
python3 mn_geospatial_scraper.py

# Check if the mineral data file was created
MINERAL_DATA_FILE="${DATA_DIR}/merged_mineral_data.geojson"
if [ -f "$MINERAL_DATA_FILE" ]; then
    echo -e "${GREEN}Scraper completed successfully. Data file created at: $MINERAL_DATA_FILE${NC}"
else
    echo -e "${RED}Scraper failed. No data file was created.${NC}"
    echo -e "${YELLOW}Generating fallback data...${NC}"
    python3 -c "from fallback_data import save_fallback_data; save_fallback_data()"
    
    if [ -f "$MINERAL_DATA_FILE" ]; then
        echo -e "${GREEN}Fallback data generated successfully.${NC}"
    else
        echo -e "${RED}Failed to generate fallback data. Using sample data.${NC}"
    fi
fi

# Start the Flask server
echo -e "${YELLOW}Starting Flask server...${NC}"
cd "$BACKEND_DIR"

# Get port from environment variable or use default
PORT=${PORT:-5001}
echo -e "${GREEN}Using port: $PORT${NC}"

# Start the server
exec python3 app.py
