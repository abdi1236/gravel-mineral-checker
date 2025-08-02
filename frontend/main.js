// Mineral Checker - Main Application
let map, mineralData = null;
let resultsSection, resourceResults, dataLoading;

// Initialize application
document.addEventListener('DOMContentLoaded', () => {
    // Get DOM elements
    resultsSection = document.getElementById('results-section');
    resourceResults = document.getElementById('resource-results');
    dataLoading = document.getElementById('data-loading');
    
    // Initialize search functionality
    initializeSearchHandlers();
    
    // Initialize map
    initializeMap();
    
    // Load initial mineral data (show all)
    loadMineralData();
});

// Initialize search handlers
function initializeSearchHandlers() {
    // Tab switching
    const tabButtons = document.querySelectorAll('.tab-btn');
    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabName = button.dataset.tab;
            switchTab(tabName);
        });
    });
    
    // Address search
    const addressSearchBtn = document.getElementById('address-search-btn');
    const addressInput = document.getElementById('address-input');
    
    addressSearchBtn?.addEventListener('click', () => {
        const address = addressInput.value.trim();
        if (address) {
            performAddressSearch(address);
        } else {
            alert('Please enter an address to search.');
        }
    });
    
    // Enter key for address search
    addressInput?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            addressSearchBtn.click();
        }
    });
    
    // Parcel search
    const parcelSearchBtn = document.getElementById('parcel-search-btn');
    const parcelInput = document.getElementById('parcel-input');
    
    parcelSearchBtn?.addEventListener('click', () => {
        const parcelId = parcelInput.value.trim();
        if (parcelId) {
            performParcelSearch(parcelId);
        } else {
            alert('Please enter a parcel ID to search.');
        }
    });
    
    // Enter key for parcel search
    parcelInput?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            parcelSearchBtn.click();
        }
    });
    
    // Filter functionality
    const applyFiltersBtn = document.getElementById('apply-filters-btn');
    const resetFiltersBtn = document.getElementById('reset-filters-btn');
    
    applyFiltersBtn?.addEventListener('click', applyFilters);
    resetFiltersBtn?.addEventListener('click', resetFilters);
}

// Switch between address and parcel tabs
function switchTab(tabName) {
    // Remove active from all tabs and content
    document.querySelectorAll('.tab-btn, .tab-content').forEach(el => {
        el.classList.remove('active');
    });
    
    // Activate selected tab and content
    const tabButton = document.querySelector(`[data-tab="${tabName}"]`);
    const tabContent = document.getElementById(`${tabName}-tab`);
    
    tabButton?.classList.add('active');
    tabContent?.classList.add('active');
}

// Perform address search
async function performAddressSearch(address) {
    console.log(`Searching for address: ${address}`);
    
    // Show results section
    resultsSection?.classList.remove('hidden');
    
    // Show loading
    showLoading('Searching for mineral data near your address...');
    
    try {
        // For demo purposes, we'll use geocoding to get coordinates
        // In a real app, you'd integrate with a geocoding service
        const coordinates = await geocodeAddress(address);
        
        if (coordinates) {
            // Update map center
            if (map) {
                map.setCenter([coordinates.lng, coordinates.lat]);
                map.setZoom(12);
                
                // Add user location marker
                addUserMarker(coordinates.lng, coordinates.lat, address);
            }
            
            // Load mineral data for the area
            await loadMineralDataForLocation(coordinates, address);
            
        } else {
            throw new Error('Address not found. Please check the address and try again.');
        }
        
    } catch (error) {
        console.error('Address search failed:', error);
        showSearchError(error.message);
    } finally {
        hideLoading();
    }
}

// Perform parcel ID search
async function performParcelSearch(parcelId) {
    console.log(`Searching for parcel ID: ${parcelId}`);
    
    // Show results section
    resultsSection?.classList.remove('hidden');
    
    // Show loading
    showLoading('Looking up parcel information...');
    
    try {
        // For demo purposes, we'll simulate parcel lookup
        // In a real app, you'd integrate with county parcel databases
        const parcelInfo = await lookupParcel(parcelId);
        
        if (parcelInfo) {
            // Update map center
            if (map) {
                map.setCenter([parcelInfo.lng, parcelInfo.lat]);
                map.setZoom(14);
                
                // Add parcel marker
                addUserMarker(parcelInfo.lng, parcelInfo.lat, `Parcel ${parcelId}`);
            }
            
            // Load mineral data for the parcel
            await loadMineralDataForLocation(parcelInfo, `Parcel ${parcelId}`);
            
            // Update property information
            updatePropertyInfo(parcelInfo);
            
        } else {
            throw new Error('Parcel ID not found. Please check the ID and try again.');
        }
        
    } catch (error) {
        console.error('Parcel search failed:', error);
        showSearchError(error.message);
    } finally {
        hideLoading();
    }
}

// Initialize map
function initializeMap() {
    const showMapError = (errorMsg = 'Map temporarily unavailable. Mineral data is still shown below.') => {
        const mapContainer = document.querySelector('.map-container');
        if (mapContainer) {
            mapContainer.innerHTML = `
                <div style="padding: 20px; text-align: center; background: #f5f5f5; border-radius: 8px;">
                    <p>${errorMsg}</p>
                    <button onclick="window.location.reload()" style="margin-top: 10px; padding: 5px 10px; background: #007cbf; color: white; border: none; border-radius: 4px; cursor: pointer;">Reload Page</button>
                </div>
            `;
        }
    };
    
    try {
        // Check if map is already initialized
        if (map) {
            console.log('Map already initialized, destroying previous instance');
            map.remove();
            map = null;
        }
        
        // Check if Mapbox is available
        if (typeof mapboxgl === 'undefined') {
            console.error('Mapbox GL JS is not loaded');
            showMapError('Mapbox GL JS is not available. Mineral data is still shown below.');
            return;
        }
        
        // Check if we have a valid token
        if (!MAPBOX_TOKEN || MAPBOX_TOKEN.trim() === '') {
            console.error('No Mapbox token provided');
            showMapError('No Mapbox access token provided. Mineral data is still shown below.');
            return;
        }
        
        console.log('Initializing map with token:', MAPBOX_TOKEN);
        
        // Set access token first, before any map operations
        mapboxgl.accessToken = MAPBOX_TOKEN;
        
        // Create a div for the map if it doesn't exist
        let mapDiv = document.getElementById('map');
        if (!mapDiv) {
            const mapContainer = document.querySelector('.map-container');
            if (mapContainer) {
                mapContainer.innerHTML = '<div id="map" style="width: 100%; height: 400px;"></div>';
                mapDiv = document.getElementById('map');
            } else {
                throw new Error('Map container not found');
            }
        }
        
        // Create map instance with error handling
        map = new mapboxgl.Map({
            container: 'map',
            style: MAPBOX_STYLE,
            center: DEFAULT_MAP_CENTER,
            zoom: DEFAULT_MAP_ZOOM,
            failIfMajorPerformanceCaveat: false, // More permissive rendering
            attributionControl: false // We'll add this manually
        });
        
        // Add attribution control separately
        map.addControl(new mapboxgl.AttributionControl({
            compact: true
        }));
        
        // Add navigation controls
        map.addControl(new mapboxgl.NavigationControl());
        
        // Add event listeners
        map.once('load', () => {
            console.log('Map loaded successfully');
            if (mineralData) {
                console.log('Adding mineral data to map after load');
                addMineralDataToMap(mineralData);
            }
        });
        
        map.on('error', (e) => {
            console.error('Map error:', e);
            showMapError(`Map error: ${e.error?.message || 'Unknown error'}`); 
        });
        
        // Add a timeout to check if map loads
        setTimeout(() => {
            if (map && !map.loaded()) {
                console.warn('Map taking too long to load, might be an issue with the token');
                showMapError('Map is taking too long to load. This might be due to network issues or an invalid token. Mineral data is still shown below.');
            }
        }, 5000);
        
        return map;
    } catch (error) {
        console.error('Map initialization failed:', error);
        showMapError(`Could not initialize map: ${error.message}. Mineral data is still shown below.`);
        return null;
    }
}

// Load mineral data from API
async function loadMineralData() {
    dataLoading?.classList.remove('hidden');
    
    try {
        // Try to fetch from API
        console.log('Fetching mineral data from API:', MINERALS_API_URL);
        let response = await fetch(MINERALS_API_URL);
        
        // If API fails, try to load mock data
        if (!response.ok) {
            console.warn(`API returned ${response.status}, falling back to mock data`);
            response = await fetch(MOCK_DATA_PATH);
            if (!response.ok) throw new Error(`Failed to load mock data: HTTP ${response.status}`);
        }
        
        mineralData = await response.json();
        console.log(`Loaded ${mineralData.features?.length || 0} mineral deposits`);
        
        // Show results section
        resultsSection?.classList.remove('hidden');
        
        // Update UI with mineral data
        updateResourceSummary(mineralData);
        
        // Add to map when ready
        if (map) {
            // Always wait for the style to be fully loaded
            if (map.isStyleLoaded()) {
                console.log('Map style already loaded, adding mineral data');
                addMineralDataToMap(mineralData);
            } else {
                console.log('Waiting for map style to load before adding data');
                map.once('style.load', () => {
                    console.log('Map style loaded, now adding mineral data');
                    addMineralDataToMap(mineralData);
                });
            }
        } else {
            console.warn('Map not initialized, cannot add mineral data');
            // Still show the data in the UI even if map isn't available
        }
        
    } catch (error) {
        console.error('Failed to load mineral data:', error);
        hideLoading();
        // Add UI fallback when data fails to load
        if (resourceResults) {
            resourceResults.innerHTML = '<div class="error-message"><p>No data available yet.</p><p>The mineral data service is currently unavailable. Please try again later.</p></div>';
        }
    } finally {
        dataLoading?.classList.add('hidden');
    }
}

// Update resource summary
function updateResourceSummary(data) {
    if (!resourceResults || !data?.features) {
        resourceResults && (resourceResults.innerHTML = '<p>No mineral data available</p>');
        return;
    }
    
    // Count deposits by type
    const depositCounts = {};
    data.features.forEach(feature => {
        const props = feature.properties || {};
        const type = (props.resource_type || props.RESOURCE_TYPE || props.TYPE || 'unknown').toLowerCase();
        depositCounts[type] = (depositCounts[type] || 0) + 1;
    });
    
    const totalDeposits = data.features.length;
    
    // Build HTML
    let html = `<div class="summary-info">
        <h3>Mineral Deposits Found</h3>
        <p>Total deposits in area: <strong>${totalDeposits}</strong></p>
    </div>`;
    
    if (Object.keys(depositCounts).length > 0) {
        html += '<div class="deposit-types"><h4>By Type:</h4>';
        Object.keys(depositCounts).sort().forEach(type => {
            const resourceType = RESOURCE_TYPES[type] || { color: '#888888', label: type };
            html += `
                <div class="deposit-type" style="margin: 8px 0; display: flex; align-items: center;">
                    <span style="display: inline-block; width: 20px; height: 20px; background-color: ${resourceType.color}; margin-right: 10px; border-radius: 3px;"></span>
                    <span><strong>${resourceType.label}:</strong> ${depositCounts[type]} deposits</span>
                </div>`;
        });
        html += '</div>';
    }
    
    resourceResults.innerHTML = html;
}

// Add mineral data to map
function addMineralDataToMap(data) {
    if (!map || !data?.features) {
        console.warn('Cannot add mineral data to map: map or data not available');
        return;
    }
    
    try {
        console.log('Adding mineral data to map:', data.features.length, 'features');
        
        // Remove existing source if it exists
        if (map.getSource('minerals')) {
            // Remove dependent layers first
            if (map.getLayer('mineral-points')) map.removeLayer('mineral-points');
            if (map.getLayer('mineral-polygons')) map.removeLayer('mineral-polygons');
            if (map.getLayer('mineral-polygons-outline')) map.removeLayer('mineral-polygons-outline');
            // Then remove the source
            map.removeSource('minerals');
        }
        
        // Add source with the GeoJSON data
        map.addSource('minerals', { 
            type: 'geojson', 
            data: data,
            generateId: true // Auto-generate IDs for features
        });
        
        // Add point layer with color based on resource type
        map.addLayer({
            id: 'mineral-points',
            type: 'circle',
            source: 'minerals',
            filter: ['==', ['geometry-type'], 'Point'],
            paint: {
                'circle-radius': 8,
                // Use resource type to determine color
                'circle-color': [
                    'match',
                    ['get', 'resource_type'],
                    'sand', RESOURCE_TYPES.sand.color,
                    'gravel', RESOURCE_TYPES.gravel.color,
                    'rock', RESOURCE_TYPES.rock.color,
                    'limestone', RESOURCE_TYPES.limestone.color,
                    'clay', RESOURCE_TYPES.clay.color,
                    'peat', RESOURCE_TYPES.peat.color,
                    'mineral', RESOURCE_TYPES.mineral.color,
                    RESOURCE_TYPES.unknown.color // default color
                ],
                'circle-stroke-width': 2,
                'circle-stroke-color': '#ffffff'
            }
        });
        
        // Add polygon layers with color based on resource type
        map.addLayer({
            id: 'mineral-polygons',
            type: 'fill',
            source: 'minerals',
            filter: ['==', ['geometry-type'], 'Polygon'],
            paint: {
                'fill-color': [
                    'match',
                    ['get', 'resource_type'],
                    'sand', RESOURCE_TYPES.sand.color,
                    'gravel', RESOURCE_TYPES.gravel.color,
                    'rock', RESOURCE_TYPES.rock.color,
                    'limestone', RESOURCE_TYPES.limestone.color,
                    'clay', RESOURCE_TYPES.clay.color,
                    'peat', RESOURCE_TYPES.peat.color,
                    'mineral', RESOURCE_TYPES.mineral.color,
                    RESOURCE_TYPES.unknown.color // default color
                ],
                'fill-opacity': 0.6
            }
        });
        
        // Add polygon outline layer
        map.addLayer({
            id: 'mineral-polygons-outline',
            type: 'line',
            source: 'minerals',
            filter: ['==', ['geometry-type'], 'Polygon'],
            paint: {
                'line-color': '#000000',
                'line-width': 1
            }
        });
        
        // Add click handler for points and polygons
        ['mineral-points', 'mineral-polygons'].forEach(layerId => {
            map.on('click', layerId, (e) => {
                const props = e.features[0].properties;
                const resourceType = props.resource_type || 'unknown';
                const typeColor = RESOURCE_TYPES[resourceType]?.color || RESOURCE_TYPES.unknown.color;
                
                const content = `
                    <div style="border-top: 4px solid ${typeColor}; padding: 10px;">
                        <h3>${props.name || 'Mineral Deposit'}</h3>
                        <p><strong>Type:</strong> ${RESOURCE_TYPES[resourceType]?.label || 'Unknown'}</p>
                        <p><strong>County:</strong> ${props.county || 'Unknown'}</p>
                        ${props.annual_production ? `<p><strong>Production:</strong> ${props.annual_production}</p>` : ''}
                        ${props.owner ? `<p><strong>Owner:</strong> ${props.owner}</p>` : ''}
                        ${props.status ? `<p><strong>Status:</strong> ${props.status}</p>` : ''}
                        ${props.permit_id ? `<p><strong>Permit ID:</strong> ${props.permit_id}</p>` : ''}
                    </div>
                `;
                
                new mapboxgl.Popup()
                    .setLngLat(e.lngLat)
                    .setHTML(content)
                    .addTo(map);
            });
            
            // Change cursor on hover
            map.on('mouseenter', layerId, () => {
                map.getCanvas().style.cursor = 'pointer';
            });
            
            map.on('mouseleave', layerId, () => {
                map.getCanvas().style.cursor = '';
            });
        });
        
        console.log('Successfully added mineral data to map');
        
    } catch (error) {
        console.error('Failed to add mineral data to map:', error);
    }
}

// Geocode address (demo implementation)
async function geocodeAddress(address) {
    // For demo purposes, return coordinates for Minnesota locations
    // In a real app, you'd use a geocoding service like Mapbox or Google
    const demoAddresses = {
        'minneapolis': { lat: 44.9778, lng: -93.2650, city: 'Minneapolis' },
        'saint paul': { lat: 44.9537, lng: -93.0900, city: 'Saint Paul' },
        'duluth': { lat: 46.7867, lng: -92.1005, city: 'Duluth' },
        'rochester': { lat: 44.0121, lng: -92.4802, city: 'Rochester' },
        'bloomington': { lat: 44.8408, lng: -93.2982, city: 'Bloomington' }
    };
    
    const normalizedAddress = address.toLowerCase();
    
    // Check for exact matches
    for (const [key, coords] of Object.entries(demoAddresses)) {
        if (normalizedAddress.includes(key)) {
            return { ...coords, address: address };
        }
    }
    
    // Default to Minneapolis area for demo
    return { 
        lat: 44.9778 + (Math.random() - 0.5) * 0.1, 
        lng: -93.2650 + (Math.random() - 0.5) * 0.1, 
        address: address,
        city: 'Minnesota'
    };
}

// Lookup parcel information with mock data fallback
async function lookupParcel(parcelId) {
    console.log(`Looking up parcel information for: ${parcelId}`);
    try {
        // Try to call backend API first
        const apiUrl = `${API_BASE_URL}/api/check-land?parcelId=${encodeURIComponent(parcelId)}`;
        
        try {
            const response = await fetch(apiUrl, { signal: AbortSignal.timeout(3000) });
            if (response.ok) {
                const data = await response.json();
                console.log('Parcel data from API:', data);
                return data;
            }
            console.warn(`API returned status ${response.status} for parcel lookup`);
        } catch (apiError) {
            console.warn('Failed to fetch parcel data from API:', apiError);
        }
        
        // Fallback to mock data if API fails
        console.log('Falling back to mock parcel data');
        const mockResponse = await fetch('./mock-data/parcel-info.json');
        if (mockResponse.ok) {
            const mockData = await mockResponse.json();
            const mockParcel = mockData.parcels.find(p => p.parcelId === parcelId);
            
            if (mockParcel) {
                console.log('Found mock parcel data:', mockParcel);
                return mockParcel;
            }
            
            // If parcel ID not found in mock data but format looks valid, return first mock parcel
            if (/^\d{9}$/.test(parcelId)) {
                console.log('Using first mock parcel as fallback');
                return mockData.parcels[0];
            }
        }
        
        return null;
    } catch (error) {
        console.error('Error in parcel lookup:', error);
        return null;
    }
}

// Load mineral data for specific location with mock data fallback
async function loadMineralDataForLocation(location, searchTerm) {
    try {
        let allData;
        let quarryData;
        
        // Try to load mineral data from API
        try {
            console.log('Fetching mineral data from API...');
            const response = await fetch(MINERALS_API_URL, { signal: AbortSignal.timeout(3000) });
            if (response.ok) {
                allData = await response.json();
                console.log(`Loaded ${allData.features?.length || 0} mineral features from API`);
            } else {
                console.warn(`API returned status ${response.status} for minerals`);
            }
        } catch (apiError) {
            console.warn('Failed to fetch mineral data from API:', apiError);
        }
        
        // Fallback to mock mineral data if API fails
        if (!allData || !allData.features) {
            console.log('Falling back to mock mineral data');
            try {
                const mockResponse = await fetch('./mock-data/minerals.json');
                if (mockResponse.ok) {
                    allData = await mockResponse.json();
                    console.log(`Loaded ${allData.features?.length || 0} mineral features from mock data`);
                } else {
                    console.error('Failed to load mock mineral data');
                    allData = { type: 'FeatureCollection', features: [] };
                }
            } catch (mockError) {
                console.error('Error loading mock mineral data:', mockError);
                allData = { type: 'FeatureCollection', features: [] };
            }
        }
        
        // Try to load quarry data from API
        try {
            console.log('Fetching quarry data from API...');
            const quarryResponse = await fetch(`${API_BASE_URL}/api/quarries`, { signal: AbortSignal.timeout(3000) });
            if (quarryResponse.ok) {
                quarryData = await quarryResponse.json();
                console.log(`Loaded ${quarryData.features?.length || 0} quarry features from API`);
            } else {
                console.warn(`API returned status ${quarryResponse.status} for quarries`);
            }
        } catch (apiError) {
            console.warn('Failed to fetch quarry data from API:', apiError);
        }
        
        // Fallback to mock quarry data if API fails
        if (!quarryData || !quarryData.features) {
            console.log('Falling back to mock quarry data');
            try {
                const mockResponse = await fetch('./mock-data/quarries.json');
                if (mockResponse.ok) {
                    quarryData = await mockResponse.json();
                    console.log(`Loaded ${quarryData.features?.length || 0} quarry features from mock data`);
                } else {
                    console.error('Failed to load mock quarry data');
                    quarryData = { type: 'FeatureCollection', features: [] };
                }
            } catch (mockError) {
                console.error('Error loading mock quarry data:', mockError);
                quarryData = { type: 'FeatureCollection', features: [] };
            }
        }
        
        // Filter mineral data within radius of location (demo: 10km radius)
        const nearbyFeatures = allData.features.filter(feature => {
            if (!feature.geometry || !feature.geometry.coordinates) return false;
            
            // Simple distance calculation
            const featureLat = feature.geometry.coordinates[1];
            const featureLng = feature.geometry.coordinates[0];
            const distance = calculateDistance(
                location.lat || location.coordinates?.lat, 
                location.lng || location.coordinates?.lng,
                featureLat, 
                featureLng
            );
            return distance <= 10; // Within 10km
        });
        
        const filteredData = {
            type: 'FeatureCollection',
            features: nearbyFeatures
        };
        
        // Update UI with filtered data
        updateResourceSummary(filteredData);
        updateNearbyQuarries(quarryData, location);
        updateLeaseResults(filteredData, location);
        
        // Add to map
        if (map) {
            // Always wait for the style to be fully loaded
            if (map.isStyleLoaded()) {
                console.log('Map style already loaded, adding filtered mineral data');
                addMineralDataToMap(filteredData);
            } else {
                console.log('Waiting for map style to load before adding filtered data');
                map.once('style.load', () => {
                    console.log('Map style loaded, now adding filtered mineral data');
                    addMineralDataToMap(filteredData);
                });
            }
        } else {
            console.warn('Map not initialized, cannot add filtered mineral data');
        }
        
        return filteredData;
        
    } catch (error) {
        console.error('Failed to load location-specific mineral data:', error);
        throw error;
    }
}

// Calculate distance between two points (Haversine formula)
function calculateDistance(lat1, lng1, lat2, lng2) {
    const R = 6371; // Earth's radius in km
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLng = (lng2 - lng1) * Math.PI / 180;
    const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
              Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
              Math.sin(dLng/2) * Math.sin(dLng/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    return R * c;
}

// Add user marker to map
function addUserMarker(lng, lat, label) {
    if (!map) return;
    
    // Remove existing user marker
    if (map.getLayer('user-marker')) {
        map.removeLayer('user-marker');
        map.removeSource('user-marker');
    }
    
    // Add new user marker
    map.addSource('user-marker', {
        type: 'geojson',
        data: {
            type: 'Feature',
            geometry: {
                type: 'Point',
                coordinates: [lng, lat]
            },
            properties: {
                title: label
            }
        }
    });
    
    map.addLayer({
        id: 'user-marker',
        type: 'circle',
        source: 'user-marker',
        paint: {
            'circle-radius': 10,
            'circle-color': '#007cbf',
            'circle-stroke-width': 3,
            'circle-stroke-color': '#fff'
        }
    });
    
    // Add click handler for user marker
    map.on('click', 'user-marker', (e) => {
        new mapboxgl.Popup()
            .setLngLat(e.lngLat)
            .setHTML(`<h3>${label}</h3><p>Your search location</p>`)
            .addTo(map);
    });
}

// Show loading state
function showLoading(message = 'Loading...') {
    if (dataLoading) {
        dataLoading.querySelector('span').textContent = message;
        dataLoading.classList.remove('hidden');
    }
}

// Hide loading state
function hideLoading() {
    dataLoading?.classList.add('hidden');
}

// Show search error
function showSearchError(message) {
    if (resourceResults) {
        resourceResults.innerHTML = `
            <div style="text-align: center; padding: 20px; color: #d32f2f;">
                <h3>Search Error</h3>
                <p>${message}</p>
                <button onclick="location.reload()" style="margin-top: 10px; padding: 8px 16px; background: #007cbf; color: white; border: none; border-radius: 4px; cursor: pointer;">Try Again</button>
            </div>
        `;
    }
}

// Update nearby quarries information
function updateNearbyQuarries(data, location) {
    const quarryResults = document.getElementById('quarry-results');
    if (!quarryResults) {
        console.warn('Quarry results element not found');
        return;
    }
    
    // Clear loading spinner
    quarryResults.innerHTML = '';
    
    if (!data || !data.features) {
        quarryResults.innerHTML = '<p>No quarry data available</p>';
        return;
    }
    
    try {
        // Find active quarries within 20km of the location
        const activeQuarries = data.features.filter(feature => 
            feature.properties && feature.properties.status === 'active'
        );
        
        let html = `<p><strong>${activeQuarries.length}</strong> active quarries found nearby</p>`;
        
        if (activeQuarries.length > 0) {
            html += '<div style="margin-top: 10px;">';
            activeQuarries.slice(0, 3).forEach(quarry => {
                const props = quarry.properties || {};
                html += `
                    <div style="margin: 8px 0; padding: 8px; background: #f5f5f5; border-radius: 4px;">
                        <strong>${props.name || 'Quarry'}</strong><br>
                        <small>Type: ${props.resource_type || 'Unknown'} | Owner: ${props.owner || 'Unknown'}</small>
                    </div>
                `;
            });
            html += '</div>';
        } else {
            html += '<p>No active quarries found in your area.</p>';
        }
        
        quarryResults.innerHTML = html;
    } catch (error) {
        console.error('Error updating nearby quarries:', error);
        quarryResults.innerHTML = '<p>Error loading quarry data</p>';
    }
}

// Update property information
function updatePropertyInfo(parcelInfo) {
    const propertyResults = document.getElementById('property-results');
    if (!propertyResults) {
        console.warn('Property results element not found');
        return;
    }
    
    // Clear loading spinner
    propertyResults.innerHTML = '';
    
    if (!parcelInfo) {
        propertyResults.innerHTML = '<p>No property information available</p>';
        return;
    }
    
    try {
        const html = `
            <div>
                <p><strong>Parcel ID:</strong> ${parcelInfo.parcelId || 'N/A'}</p>
                <p><strong>County:</strong> ${parcelInfo.county || 'N/A'}</p>
                <p><strong>Size:</strong> ${parcelInfo.acres || 'N/A'} acres</p>
                <p><strong>Zoning:</strong> ${parcelInfo.zoning || 'N/A'}</p>
                <p><strong>Assessed Value:</strong> ${parcelInfo.assessedValue || 'N/A'}</p>
                ${parcelInfo.owner ? `<p><strong>Owner:</strong> ${parcelInfo.owner}</p>` : ''}
            </div>
        `;
        
        propertyResults.innerHTML = html;
    } catch (error) {
        console.error('Error updating property information:', error);
        propertyResults.innerHTML = '<p>Error loading property information</p>';
    }
}

// Update lease potential information
function updateLeaseResults(data, location) {
    const leaseResults = document.getElementById('lease-results');
    if (!leaseResults) {
        console.warn('Lease results element not found');
        return;
    }
    
    // Clear loading spinner
    leaseResults.innerHTML = '';
    
    if (!data || !data.features) {
        leaseResults.innerHTML = '<p>No lease data available</p>';
        return;
    }
    
    try {
        // Calculate lease potential based on mineral deposits
        const mineralDeposits = data.features.filter(feature => 
            feature.properties && feature.properties.resource_type
        );
        
        // Simple algorithm to determine lease potential
        let potentialScore = 0;
        let potentialLevel = 'Low';
        let potentialColor = '#FFC107';
        
        if (mineralDeposits.length > 0) {
            // More deposits = higher potential
            potentialScore = mineralDeposits.length;
            
            // Adjust based on resource types (some are more valuable)
            mineralDeposits.forEach(deposit => {
                const type = deposit.properties.resource_type;
                if (type === 'gravel' || type === 'sand') potentialScore += 1;
                if (type === 'rock' || type === 'limestone') potentialScore += 2;
                if (type === 'mineral') potentialScore += 3;
            });
            
            // Determine level based on score
            if (potentialScore >= 15) {
                potentialLevel = 'Very High';
                potentialColor = '#4CAF50';
            } else if (potentialScore >= 10) {
                potentialLevel = 'High';
                potentialColor = '#8BC34A';
            } else if (potentialScore >= 5) {
                potentialLevel = 'Medium';
                potentialColor = '#FFEB3B';
            }
        }
        
        // Create HTML for lease potential
        const html = `
            <div>
                <div style="display: flex; align-items: center; margin-bottom: 15px;">
                    <div style="width: 60px; height: 60px; border-radius: 50%; background-color: ${potentialColor}; display: flex; align-items: center; justify-content: center; margin-right: 15px;">
                        <span style="color: white; font-weight: bold; font-size: 18px;">${potentialLevel}</span>
                    </div>
                    <div>
                        <p><strong>Lease Potential:</strong> ${potentialLevel}</p>
                        <p><small>Based on ${mineralDeposits.length} mineral deposits in your area</small></p>
                    </div>
                </div>
                <p>Estimated value: ${potentialScore > 10 ? '$$$' : potentialScore > 5 ? '$$' : '$'}</p>
                <p><small>Contact our experts for a detailed assessment</small></p>
            </div>
        `;
        
        leaseResults.innerHTML = html;
    } catch (error) {
        console.error('Error updating lease potential:', error);
        leaseResults.innerHTML = '<p>Error calculating lease potential</p>';
    }
}

// Apply filters
function applyFilters() {
    const countyFilter = document.getElementById('county-filter')?.value;
    const depositFilter = document.getElementById('deposit-filter')?.value;
    
    console.log('Applying filters:', { county: countyFilter, deposit: depositFilter });
    
    // Reload data with filters
    loadMineralDataWithFilters(countyFilter, depositFilter);
}

// Reset filters
function resetFilters() {
    const countyFilter = document.getElementById('county-filter');
    const depositFilter = document.getElementById('deposit-filter');
    
    if (countyFilter) countyFilter.value = '';
    if (depositFilter) depositFilter.value = '';
    
    // Reload all data
    loadMineralData();
}

// Load mineral data with filters
async function loadMineralDataWithFilters(county, depositType) {
    showLoading('Applying filters...');
    
    try {
        let url = MINERALS_API_URL;
        const params = new URLSearchParams();
        
        if (county) params.append('county', county);
        if (depositType) params.append('type', depositType);
        
        if (params.toString()) {
            url += '?' + params.toString();
        }
        
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        console.log(`Loaded ${data.features?.length || 0} filtered mineral deposits`);
        
        updateResourceSummary(data);
        
        if (map?.isStyleLoaded()) {
            addMineralDataToMap(data);
        }
        
    } catch (error) {
        console.error('Failed to load filtered data:', error);
        showSearchError('Failed to apply filters. Please try again.');
    } finally {
        hideLoading();
    }
}

// Legacy tab functionality (kept for compatibility)
function showTab(tabName) {
    switchTab(tabName);
}
