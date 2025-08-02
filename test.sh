#!/bin/bash
# End-to-end test script for Gravel Mineral Checker
# Tests the entire data flow: scraper -> backend -> frontend

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directories
PROJECT_ROOT="$(pwd)"
BACKEND_DIR="${PROJECT_ROOT}/backend"
FRONTEND_DIR="${PROJECT_ROOT}/frontend"
DATA_DIR="${BACKEND_DIR}/data/processed"

# Configuration
DEFAULT_COUNTIES=("Hennepin" "Ramsey")
BACKEND_PORT=5001
FRONTEND_PORT=8080
MINERAL_DATA_FILE="${DATA_DIR}/merged_mineral_data.geojson"

# Function to print section headers
print_header() {
    echo -e "\n${BLUE}======================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}======================================${NC}"
}

# Function to check if a process is running on a specific port
check_port() {
    lsof -i:$1 -sTCP:LISTEN >/dev/null 2>&1
    return $?
}

# Function to kill process running on a specific port
kill_port() {
    local port=$1
    local pid=$(lsof -t -i:$port -sTCP:LISTEN)
    if [ ! -z "$pid" ]; then
        echo -e "${YELLOW}Killing process on port $port (PID: $pid)${NC}"
        kill -9 $pid
    fi
}

# Create data directory if it doesn't exist
mkdir -p "$DATA_DIR"

# Clean up any existing processes
print_header "Cleaning up existing processes"
kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT
echo -e "${GREEN}Cleanup complete${NC}"

# Run the scraper for test counties
print_header "Running scraper for test counties"
cd "$BACKEND_DIR"
echo -e "${YELLOW}Running scraper for counties: ${DEFAULT_COUNTIES[*]}${NC}"
python3 mn_geospatial_scraper.py --counties "${DEFAULT_COUNTIES[@]}"

# Check if the mineral data file was created
if [ -f "$MINERAL_DATA_FILE" ]; then
    echo -e "${GREEN}Scraper completed successfully. Data file created at: $MINERAL_DATA_FILE${NC}"
    
    # Show file size and first few lines
    echo -e "${YELLOW}File size: $(du -h "$MINERAL_DATA_FILE" | cut -f1)${NC}"
    echo -e "${YELLOW}First 10 lines of data:${NC}"
    head -n 10 "$MINERAL_DATA_FILE"
else
    echo -e "${RED}Scraper failed. No data file was created.${NC}"
    echo -e "${YELLOW}Generating fallback data...${NC}"
    python3 -c "from fallback_data import generate_fallback_data; generate_fallback_data('$MINERAL_DATA_FILE')"
    
    if [ -f "$MINERAL_DATA_FILE" ]; then
        echo -e "${GREEN}Fallback data generated successfully.${NC}"
    else
        echo -e "${RED}Failed to generate fallback data. Test cannot continue.${NC}"
        exit 1
    fi
fi

# Start the backend server
print_header "Starting backend server"
cd "$BACKEND_DIR"
echo -e "${YELLOW}Starting Flask backend on port $BACKEND_PORT${NC}"
python3 app.py &
BACKEND_PID=$!

# Wait for backend to start
echo -e "${YELLOW}Waiting for backend to start...${NC}"
sleep 3

# Check if backend is running
if check_port $BACKEND_PORT; then
    echo -e "${GREEN}Backend server started successfully on port $BACKEND_PORT${NC}"
else
    echo -e "${RED}Failed to start backend server${NC}"
    exit 1
fi

# Test backend API endpoints
print_header "Testing backend API endpoints"

# Test health endpoint
echo -e "${YELLOW}Testing /api/health endpoint...${NC}"
HEALTH_RESPONSE=$(curl -s http://localhost:$BACKEND_PORT/api/health)
if [[ "$HEALTH_RESPONSE" == *"healthy"* ]]; then
    echo -e "${GREEN}Health endpoint working: $HEALTH_RESPONSE${NC}"
else
    echo -e "${RED}Health endpoint failed: $HEALTH_RESPONSE${NC}"
fi

# Test minerals endpoint
echo -e "${YELLOW}Testing /api/minerals endpoint...${NC}"
MINERALS_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$BACKEND_PORT/api/minerals)
if [ "$MINERALS_RESPONSE" -eq 200 ]; then
    echo -e "${GREEN}Minerals endpoint returned 200 OK${NC}"
    
    # Save a sample of the response
    curl -s http://localhost:$BACKEND_PORT/api/minerals > /tmp/minerals_sample.json
    echo -e "${YELLOW}Sample response saved to /tmp/minerals_sample.json${NC}"
    
    # Check if it's valid GeoJSON
    if grep -q "FeatureCollection" /tmp/minerals_sample.json; then
        echo -e "${GREEN}Response contains valid GeoJSON FeatureCollection${NC}"
    else
        echo -e "${RED}Response does not appear to be valid GeoJSON${NC}"
    fi
else
    echo -e "${RED}Minerals endpoint failed with status code: $MINERALS_RESPONSE${NC}"
fi

# Start the frontend server
print_header "Starting frontend server"
cd "$FRONTEND_DIR"
echo -e "${YELLOW}Starting frontend server on port $FRONTEND_PORT${NC}"
python3 -m http.server $FRONTEND_PORT &
FRONTEND_PID=$!

# Wait for frontend to start
echo -e "${YELLOW}Waiting for frontend to start...${NC}"
sleep 3

# Check if frontend is running
if check_port $FRONTEND_PORT; then
    echo -e "${GREEN}Frontend server started successfully on port $FRONTEND_PORT${NC}"
else
    echo -e "${RED}Failed to start frontend server${NC}"
    exit 1
fi

# Print URLs for manual testing
print_header "Test URLs"
echo -e "${GREEN}Backend API URL: ${NC}http://localhost:$BACKEND_PORT/api/minerals"
echo -e "${GREEN}Frontend URL: ${NC}http://localhost:$FRONTEND_PORT"
echo -e "\n${YELLOW}The servers will continue running for manual testing.${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop the servers when done.${NC}"

# Wait for user to press Ctrl+C
wait
