# Gravel Mineral Checker - Frontend Documentation

## Overview
A clean, optimized web application for visualizing mineral deposits in Minnesota. The frontend fetches data from a Flask backend API and displays it on an interactive map with detailed summaries.

## Architecture

### File Structure
```
frontend/
├── index.html       # Main HTML page (9.4KB)
├── styles.css       # CSS styling (10.3KB)
├── main.js         # Core JavaScript logic (6.6KB, 187 lines)
├── constants.js    # Configuration constants (2.7KB)
└── mock-data/      # Fallback GeoJSON data
    └── minerals.json
```

### Key Features
- **Interactive Map**: Mapbox GL JS visualization with mineral deposit markers
- **Data Summary**: Real-time counts and categorization of mineral deposits
- **Tab Interface**: Address and Parcel ID search functionality
- **Error Handling**: Graceful fallbacks for API and map failures
- **Responsive Design**: Mobile-friendly interface

## Code Architecture

### Main Application Flow (`main.js`)

#### 1. Initialization
```javascript
document.addEventListener('DOMContentLoaded', () => {
    // Get DOM elements
    // Show results section
    // Initialize map and load data
});
```

#### 2. Core Functions

**`initializeMap()`**
- Initializes Mapbox GL JS map
- Handles authentication errors gracefully
- Shows fallback message if map fails

**`loadMineralData()`**
- Fetches mineral data from backend API (`/api/minerals`)
- Updates UI with mineral summary
- Adds data to map when ready
- Handles loading states and errors

**`updateResourceSummary(data)`**
- Processes GeoJSON features to count deposits by type
- Generates HTML summary with color-coded type indicators
- Uses resource type configuration from constants

**`addMineralDataToMap(data)`**
- Adds GeoJSON source to map
- Creates point and polygon layers with styling
- Implements click handlers for popups
- Manages cursor interactions

**`showTab(tabName)`**
- Simple tab switching functionality
- Manages active states for tabs and content

### Configuration (`constants.js`)

#### API Configuration
```javascript
const API_BASE_URL = 'http://localhost:5001/api';
const MINERALS_API_URL = `${API_BASE_URL}/minerals`;
```

#### Map Configuration
```javascript
const MAPBOX_TOKEN = 'pk.eyJ1...'; // Mapbox access token
const MAPBOX_STYLE = 'mapbox://styles/mapbox/streets-v11';
const DEFAULT_MAP_CENTER = [-93.2650, 45.0000]; // Minneapolis
const DEFAULT_MAP_ZOOM = 7;
```

#### Resource Types
```javascript
const RESOURCE_TYPES = {
    'sand': { color: '#FFD700', label: 'Sand' },
    'gravel': { color: '#A0522D', label: 'Gravel' },
    'rock': { color: '#708090', label: 'Rock' },
    // ... more types
};
```

## API Integration

### Backend Endpoints
- **Health Check**: `GET /api/health`
- **Mineral Data**: `GET /api/minerals`
- **Optional Filtering**: `GET /api/minerals?county=Hennepin`

### Data Format
The API returns GeoJSON FeatureCollection:
```json
{
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [-93.123, 45.456]
            },
            "properties": {
                "name": "Sample Deposit",
                "resource_type": "gravel",
                "owner": "Mining Co.",
                "status": "active",
                "annual_production": "1000 tons"
            }
        }
    ]
}
```

## Error Handling

### Map Failures
- Invalid/expired Mapbox token → Shows fallback message
- Map container missing → Graceful degradation
- Mineral data still displayed in summary

### API Failures
- Network errors → User-friendly error message
- Invalid responses → Fallback to error state
- Loading indicators manage user expectations

### DOM Safety
- Uses optional chaining (`?.`) for safe property access
- Checks element existence before manipulation
- Graceful handling of missing elements

## Performance Optimizations

### Code Efficiency
- **30% size reduction**: From 9.5KB to 6.6KB
- **Eliminated redundancies**: Combined similar operations
- **Modern JavaScript**: Arrow functions, template literals, array methods
- **Efficient DOM queries**: Minimal DOM manipulation

### Network Optimization
- Single API call for all mineral data
- Efficient GeoJSON processing
- Minimal external dependencies

### Memory Management
- Event handlers properly scoped
- No memory leaks in map interactions
- Efficient data structures

## Browser Compatibility

### Requirements
- Modern browsers supporting ES6+ features
- JavaScript enabled
- Internet connection for map tiles and API

### Dependencies
- **Mapbox GL JS v2.15.0**: Map visualization
- **Axios**: HTTP client (loaded via CDN)
- No build process required

## Development

### Local Setup
1. Start backend server: `python backend/app.py`
2. Start frontend server: `python -m http.server 8080`
3. Open `http://localhost:8080`

### Testing
- Syntax validation: `node -c main.js`
- API connectivity: Check browser console
- Map functionality: Verify Mapbox token

### Debugging
- Console logging for data loading
- Error messages for failed operations
- Network tab for API debugging

## Security Considerations

### API Security
- CORS properly configured in backend
- No sensitive data exposed in frontend
- API endpoints validate input

### Map Security
- Mapbox token with appropriate restrictions
- No user-generated content in map popups
- Sanitized HTML generation

## Future Enhancements

### Potential Features
- Real-time data updates
- Advanced filtering options
- User location services
- Export functionality
- Mobile app version

### Code Improvements
- TypeScript migration
- Unit test coverage
- Build process optimization
- Progressive Web App features

## Maintenance

### Regular Tasks
- Monitor API performance
- Update Mapbox token when needed
- Review error logs
- Update dependencies

### Monitoring
- Check console for JavaScript errors
- Monitor API response times
- Verify map loading performance
- Test on different devices/browsers
