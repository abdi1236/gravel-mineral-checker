/**
 * Constants for the Gravel Mineral Checker frontend
 * Non-module version for compatibility
 */

// API configuration
// Using relative URL for deployment compatibility
const API_BASE_URL = '/api';
const API_ENDPOINTS = {
    MINERALS: `${API_BASE_URL}/minerals`,
    DATASETS: `${API_BASE_URL}/datasets`,
    HEALTH: `${API_BASE_URL}/health`
};

// Mapbox configuration
// Using a reliable public token for development purposes
const MAPBOX_TOKEN = 'pk.eyJ1IjoibWFwYm94IiwiYSI6ImNpemRsczJoajAwMHIyd29laTRuNHdwbnoifQ.aPQVxwjP0FyZUmIwOxK1nw';
const MAPBOX_STYLE = 'mapbox://styles/mapbox/streets-v11';
const DEFAULT_MAP_CENTER = [-93.2650, 45.0000]; // Minneapolis
const DEFAULT_MAP_ZOOM = 7;

// Minnesota counties
const MN_COUNTIES = [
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
];

// Resource types and their colors
const RESOURCE_TYPES = {
    'sand': {
        color: '#FFD700', // Gold
        label: 'Sand'
    },
    'gravel': {
        color: '#A0522D', // Sienna
        label: 'Gravel'
    },
    'rock': {
        color: '#708090', // Slate Gray
        label: 'Rock'
    },
    'limestone': {
        color: '#F5F5DC', // Beige
        label: 'Limestone'
    },
    'clay': {
        color: '#D2691E', // Chocolate
        label: 'Clay'
    },
    'peat': {
        color: '#8B4513', // Saddle Brown
        label: 'Peat'
    },
    'mineral': {
        color: '#9370DB', // Medium Purple
        label: 'Mineral'
    },
    'unknown': {
        color: '#888888', // Gray
        label: 'Unknown'
    }
};

// Debug mode
const DEBUG_MODE = true;

// Mock data path for fallback
const MOCK_DATA_PATH = './mock-data/minerals.json';

// Convenience constants
const MINERALS_API_URL = API_ENDPOINTS.MINERALS;
const DATASETS_API_URL = API_ENDPOINTS.DATASETS;
const HEALTH_API_URL = API_ENDPOINTS.HEALTH;
