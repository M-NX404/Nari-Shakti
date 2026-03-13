

import streamlit as st
import ee
import folium
from streamlit_folium import st_folium
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
import time
import random
import numpy as np
import json
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple

# ==============================================================================
# SECTION 1: GLOBAL CONFIGURATION & AUTHENTICATION
# ==============================================================================

st.set_page_config(
    layout="wide",
    page_title="Nari Shakti: Viksit Bharat Command Center",
    page_icon="🇮🇳",
    initial_sidebar_state="expanded"
)

# Constants
PROJECT_ID = 'emerald-skill-479306-i0'
APP_VERSION = "9.0.0-Enterprise"


@st.cache_resource
def initialize_earth_engine():
    """
    Securely initializes Google Earth Engine with the specific project ID.
    Implements a fail-safe mechanism for different environment contexts.
    """
    try:
        # Attempt 1: Standard Initialization
        ee.Initialize(project=PROJECT_ID)
        return True, "Standard Auth Success"
    except Exception as e1:
        try:
            # Attempt 2: Service Account (Cloud Environment)
            if "gcp_service_account" in st.secrets:
                service_account = st.secrets["gcp_service_account"]
                credentials = ee.ServiceAccountCredentials(
                    service_account["client_email"],
                    key_data=json.dumps(dict(service_account))
                )
                ee.Initialize(credentials=credentials, project=PROJECT_ID)
                return True, "Service Account Success"
            else:
                raise Exception("No secrets found.")
        except Exception as e2:
            try:
                # Attempt 3: Interactive Authentication (Localhost fallback)
                ee.Authenticate()
                ee.Initialize(project=PROJECT_ID)
                return True, "Interactive Auth Success"
            except Exception as e3:
                return False, f"CRITICAL FAILURE: {str(e3)}"


# Initialize System
auth_status, auth_msg = initialize_earth_engine()
if not auth_status:
    st.error(f"🛑 GEE Initialization Failed. Error: {auth_msg}")
    st.stop()

# ==============================================================================
# SECTION 2: EXTENSIVE DATA DICTIONARY (THE KNOWLEDGE BASE)
# ==============================================================================

INDIA_GEO_DATA = {
    "Andhra Pradesh": [
        "Anantapur", "Chittoor", "East Godavari", "Guntur", "Krishna", "Kurnool",
        "Prakasam", "Srikakulam", "Sri Potti Sriramulu Nellore", "Visakhapatnam",
        "Vizianagaram", "West Godavari", "Y.S.R."
    ],
    "Arunachal Pradesh": [
        "Anjaw", "Changlang", "Dibang Valley", "East Kameng", "East Siang",
        "Kurung Kumey", "Lohit", "Lower Dibang Valley", "Lower Subansiri", "Papum Pare",
        "Tawang", "Tirap", "Upper Siang", "Upper Subansiri", "West Kameng", "West Siang"
    ],
    "Assam": [
        "Baksa", "Barpeta", "Bongaigaon", "Cachar", "Chirang", "Darrang", "Dhemaji",
        "Dhubri", "Dibrugarh", "Dima Hasao", "Goalpara", "Golaghat", "Hailakandi",
        "Jorhat", "Kamrup", "Kamrup Metropolitan", "Karbi Anglong", "Karimganj",
        "Kokrajhar", "Lakhimpur", "Morigaon", "Nagaon", "Nalbari", "Sivasagar",
        "Sonitpur", "Tinsukia", "Udalguri"
    ],
    "Bihar": [
        "Araria", "Arwal", "Aurangabad", "Banka", "Begusarai", "Bhagalpur", "Bhojpur",
        "Buxar", "Darbhanga", "Gaya", "Gopalganj", "Jamui", "Jehanabad", "Kaimur",
        "Katihar", "Khagaria", "Kishanganj", "Lakhisarai", "Madhepura", "Madhubani",
        "Munger", "Muzaffarpur", "Nalanda", "Nawada", "Pashchim Champaran", "Patna",
        "Purba Champaran", "Purnia", "Rohtas", "Saharsa", "Samastipur", "Saran",
        "Sheikhpura", "Sheohar", "Sitamarhi", "Siwan", "Supaul", "Vaishali"
    ],
    "Chhattisgarh": [
        "Bastar", "Bijapur", "Bilaspur", "Dakshin Bastar Dantewada", "Dhamtari",
        "Durg", "Janjgir-Champa", "Jashpur", "Kabirdham", "Korba", "Koriya",
        "Mahasamund", "Narayanpur", "Raigarh", "Raipur", "Rajnandgaon", "Surguja",
        "Uttar Bastar Kanker"
    ],
    "Gujarat": [
        "Ahmedabad", "Amreli", "Anand", "Banaskantha", "Bharuch", "Bhavnagar",
        "Dahod", "Dang", "Gandhinagar", "Jamnagar", "Junagadh", "Kachchh", "Kheda",
        "Mehsana", "Narmada", "Navsari", "Panch Mahals", "Patan", "Porbandar",
        "Rajkot", "Sabarkantha", "Surat", "Surendranagar", "Tapi", "Vadodara", "Valsad"
    ],
    "Haryana": [
        "Ambala", "Bhiwani", "Faridabad", "Fatehabad", "Gurgaon", "Hisar", "Jhajjar",
        "Jind", "Kaithal", "Karnal", "Kurukshetra", "Mahendragarh", "Mewat",
        "Palwal", "Panchkula", "Panipat", "Rewari", "Rohtak", "Sirsa", "Sonipat",
        "Yamunanagar"
    ],
    "Himachal Pradesh": [
        "Bilaspur", "Chamba", "Hamirpur", "Kangra", "Kinnaur", "Kullu",
        "Lahaul And Spiti", "Mandi", "Shimla", "Sirmaur", "Solan", "Una"
    ],
    "Jharkhand": [
        "Bokaro", "Chatra", "Deoghar", "Dhanbad", "Dumka", "East Singhbhum", "Garhwa",
        "Giridih", "Godda", "Gumla", "Hazaribagh", "Jamtara", "Khunti", "Koderma",
        "Latehar", "Lohardaga", "Pakur", "Palamu", "Ramgarh", "Ranchi", "Sahibganj",
        "Saraikela-Kharsawan", "Simdega", "West Singhbhum"
    ],
    "Karnataka": [
        "Bagalkot", "Bangalore Rural", "Bangalore Urban", "Belgaum", "Bellary",
        "Bidar", "Bijapur", "Chamarajanagar", "Chikkaballapura", "Chikmagalur",
        "Chitradurga", "Dakshina Kannada", "Davangere", "Dharwad", "Gadag",
        "Gulbarga", "Hassan", "Haveri", "Kodagu", "Kolar", "Koppal", "Mandya",
        "Mysore", "Raichur", "Ramanagara", "Shimoga", "Tumkur", "Udupi",
        "Uttara Kannada", "Yadgir"
    ],
    "Kerala": [
        "Alappuzha", "Ernakulam", "Idukki", "Kannur", "Kasaragod", "Kollam",
        "Kottayam", "Kozhikode", "Malappuram", "Palakkad", "Pathanamthitta",
        "Thiruvananthapuram", "Thrissur", "Wayanad"
    ],
    "Madhya Pradesh": [
        "Alirajpur", "Anuppur", "Ashoknagar", "Balaghat", "Barwani", "Betul",
        "Bhind", "Bhopal", "Burhanpur", "Chhatarpur", "Chhindwara", "Damoh",
        "Datia", "Dewas", "Dhar", "Dindori", "Guna", "Gwalior", "Harda",
        "Hoshangabad", "Indore", "Jabalpur", "Jhabua", "Katni", "Khandwa",
        "Khargone", "Mandla", "Mandsaur", "Morena", "Narsinghpur", "Neemuch",
        "Panna", "Raisen", "Rajgarh", "Ratlam", "Rewa", "Sagar", "Satna",
        "Sehore", "Seoni", "Shahdol", "Shajapur", "Sheopur", "Shivpuri",
        "Sidhi", "Singrauli", "Tikamgarh", "Ujjain", "Umaria", "Vidisha"
    ],
    "Maharashtra": [
        "Ahmednagar", "Akola", "Amravati", "Aurangabad", "Beed", "Bhandara",
        "Buldhana", "Chandrapur", "Dhule", "Gadchiroli", "Gondia", "Hingoli",
        "Jalgaon", "Jalna", "Kolhapur", "Latur", "Mumbai City", "Mumbai Suburban",
        "Nagpur", "Nanded", "Nandurbar", "Nashik", "Osmanabad", "Palghar",
        "Parbhani", "Pune", "Raigad", "Ratnagiri", "Sangli", "Satara",
        "Sindhudurg", "Solapur", "Thane", "Wardha", "Washim", "Yavatmal"
    ],
    "Manipur": [
        "Bishnupur", "Chandel", "Churachandpur", "Imphal East", "Imphal West",
        "Senapati", "Tamenglong", "Thoubal", "Ukhrul"
    ],
    "Meghalaya": [
        "East Garo Hills", "East Khasi Hills", "Jaintia Hills", "Ri Bhoi",
        "South Garo Hills", "West Garo Hills", "West Khasi Hills"
    ],
    "Mizoram": [
        "Aizawl", "Champhai", "Kolasib", "Lawngtlai", "Lunglei", "Mamit",
        "Saiha", "Serchhip"
    ],
    "Nagaland": [
        "Dimapur", "Kiphire", "Kohima", "Longleng", "Mokokchung", "Mon",
        "Peren", "Phek", "Tuensang", "Wokha", "Zunheboto"
    ],
    "Odisha": [
        "Angul", "Balangir", "Balasore", "Bargarh", "Bhadrak", "Boudh",
        "Cuttack", "Deogarh", "Dhenkanal", "Gajapati", "Ganjam", "Jagatsinghpur",
        "Jajpur", "Jharsuguda", "Kalahandi", "Kandhamal", "Kendrapara",
        "Kendujhar", "Khordha", "Koraput", "Malkangiri", "Mayurbhanj",
        "Nabarangpur", "Nayagarh", "Nuapada", "Puri", "Rayagada", "Sambalpur",
        "Subarnapur", "Sundargarh"
    ],
    "Punjab": [
        "Amritsar", "Barnala", "Bathinda", "Faridkot", "Fatehgarh Sahib",
        "Fazilka", "Firozpur", "Gurdaspur", "Hoshiarpur", "Jalandhar",
        "Kapurthala", "Ludhiana", "Mansa", "Moga", "Muktsar", "Nawanshahr",
        "Pathankot", "Patiala", "Rupnagar", "Sahibzada Ajit Singh Nagar",
        "Sangrur", "Tarn Taran"
    ],
    "Rajasthan": [
        "Ajmer", "Alwar", "Banswara", "Baran", "Barmer", "Bharatpur",
        "Bhilwara", "Bikaner", "Bundi", "Chittorgarh", "Churu", "Dausa",
        "Dholpur", "Dungarpur", "Ganganagar", "Hanumangarh", "Jaipur",
        "Jaisalmer", "Jalore", "Jhalawar", "Jhunjhunu", "Jodhpur", "Karauli",
        "Kota", "Nagaur", "Pali", "Pratapgarh", "Rajsamand", "Sawai Madhopur",
        "Sikar", "Sirohi", "Tonk", "Udaipur"
    ],
    "Sikkim": [
        "East Sikkim", "North Sikkim", "South Sikkim", "West Sikkim"
    ],
    "Tamil Nadu": [
        "Ariyalur", "Chennai", "Coimbatore", "Cuddalore", "Dharmapuri",
        "Dindigul", "Erode", "Kancheepuram", "Kanyakumari", "Karur",
        "Krishnagiri", "Madurai", "Nagapattinam", "Namakkal", "Nilgiris",
        "Perambalur", "Pudukkottai", "Ramanathapuram", "Salem", "Sivaganga",
        "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli", "Tirunelveli",
        "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur", "Vellore",
        "Viluppuram", "Virudhunagar"
    ],
    "Telangana": [
        "Adilabad", "Hyderabad", "Karimnagar", "Khammam", "Mahbubnagar",
        "Medak", "Nalgonda", "Nizamabad", "Rangareddy", "Warangal"
    ],
    "Tripura": [
        "Dhalai", "Gomati", "Khowai", "North Tripura", "Sepahijala",
        "South Tripura", "Unakoti", "West Tripura"
    ],
    "Uttar Pradesh": [
        "Agra", "Aligarh", "Allahabad", "Ambedkar Nagar", "Amethi", "Amroha",
        "Auraiya", "Azamgarh", "Baghpat", "Bahraich", "Ballia", "Balrampur",
        "Banda", "Barabanki", "Bareilly", "Basti", "Bijnor", "Budaun",
        "Bulandshahr", "Chandauli", "Chitrakoot", "Deoria", "Etah", "Etawah",
        "Faizabad", "Farrukhabad", "Fatehpur", "Firozabad", "Gautam Buddha Nagar",
        "Ghaziabad", "Ghazipur", "Gonda", "Gorakhpur", "Hamirpur", "Hapur",
        "Hardoi", "Hathras", "Jalaun", "Jaunpur", "Jhansi", "Kannauj",
        "Kanpur Dehat", "Kanpur Nagar", "Kasganj", "Kaushambi", "Kheri",
        "Kushinagar", "Lalitpur", "Lucknow", "Maharajganj", "Mahoba", "Mainpuri",
        "Mathura", "Mau", "Meerut", "Mirzapur", "Moradabad", "Muzaffarnagar",
        "Pilibhit", "Pratapgarh", "Raebareli", "Rampur", "Saharanpur",
        "Sambhal", "Sant Kabir Nagar", "Sant Ravidas Nagar", "Shahjahanpur",
        "Shamli", "Shrawasti", "Siddharthnagar", "Sitapur", "Sonbhadra",
        "Sultanpur", "Unnao", "Varanasi"
    ],
    "Uttarakhand": [
        "Almora", "Bageshwar", "Chamoli", "Champawat", "Dehradun", "Haridwar",
        "Nainital", "Pauri Garhwal", "Pithoragarh", "Rudraprayag", "Tehri Garhwal",
        "Udham Singh Nagar", "Uttarkashi"
    ],
    "West Bengal": [
        "Bankura", "Bardhaman", "Birbhum", "Cooch Behar", "Dakshin Dinajpur",
        "Darjeeling", "Hooghly", "Howrah", "Jalpaiguri", "Kolkata", "Malda",
        "Murshidabad", "Nadia", "North 24 Parganas", "Paschim Medinipur",
        "Purba Medinipur", "Purulia", "South 24 Parganas", "Uttar Dinajpur"
    ]
}

# ==============================================================================
# SECTION 3: PROFESSIONAL DESIGN SYSTEM (CSS/HTML)
# ==============================================================================

st.markdown("""
<style>
    /* CORE THEME */
    :root {
        --viksit-gold: #D4AF37;
        --viksit-saffron: #FF9933;
        --viksit-green: #138808;
        --viksit-blue: #000080;
        --dark-bg: #0E1117;
        --panel-bg: #1A1C24;
        --text-primary: #ECECEC;
        --text-secondary: #B0B0B0;
    }

    /* TYPOGRAPHY */
    @import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;500;600;700&family=Inter:wght@300;400;600&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: var(--dark-bg);
        color: var(--text-primary);
    }

    h1, h2, h3, h4, h5 {
        font-family: 'Rajdhani', sans-serif !important;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    /* CUSTOM COMPONENTS */
    
    /* 1. The Main Header */
    .command-header {
        background: linear-gradient(135deg, #000000 0%, #1a1a1a 100%);
        border-bottom: 3px solid var(--viksit-gold);
        padding: 25px;
        border-radius: 12px;
        margin-bottom: 25px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    .header-title {
        font-size: 2.8rem;
        font-weight: 700;
        background: -webkit-linear-gradient(0deg, #FF9933, #FFFFFF, #138808);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    
    .header-subtitle {
        color: var(--viksit-gold);
        font-size: 1.1rem;
        letter-spacing: 2px;
        margin-top: 5px;
    }

    /* 2. Metric Cards (Glassmorphism) */
    .metric-card {
        background: rgba(26, 28, 36, 0.8);
        backdrop-filter: blur(10px);
        border: 1px solid #333;
        border-radius: 10px;
        padding: 20px;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        position: relative;
        overflow: hidden;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        border-color: var(--viksit-gold);
        box-shadow: 0 5px 20px rgba(212, 175, 55, 0.15);
    }
    
    .metric-value {
        font-family: 'Rajdhani', sans-serif;
        font-size: 2.5rem;
        font-weight: 700;
        color: white;
    }
    
    .metric-label {
        color: var(--text-secondary);
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 5px;
    }
    
    .metric-delta {
        font-size: 0.9rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 4px;
        display: inline-block;
    }
    
    .delta-pos { background: rgba(19, 136, 8, 0.2); color: #2ecc71; }
    .delta-neg { background: rgba(231, 76, 60, 0.2); color: #e74c3c; }

    /* 3. Status Badges */
    .status-badge {
        display: inline-flex;
        align-items: center;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .status-live {
        background-color: rgba(231, 76, 60, 0.1);
        color: #e74c3c;
        border: 1px solid #e74c3c;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(231, 76, 60, 0.4); }
        70% { box-shadow: 0 0 0 10px rgba(231, 76, 60, 0); }
        100% { box-shadow: 0 0 0 0 rgba(231, 76, 60, 0); }
    }
    
    /* 4. Map Legend */
    .legend-box {
        background: rgba(0,0,0,0.8);
        border: 1px solid #444;
        border-radius: 8px;
        padding: 10px;
        font-size: 12px;
        color: white;
        margin-top: 10px;
    }
    .legend-item {
        display: flex;
        align-items: center;
        margin-bottom: 4px;
    }
    .color-box {
        width: 15px;
        height: 15px;
        margin-right: 8px;
        border-radius: 3px;
    }

    /* 5. Official Report Paper */
    .paper-doc {
        background-color: #FDFBF7;
        color: #1a1a1a;
        font-family: 'Times New Roman', serif;
        padding: 40px;
        box-shadow: 0 0 25px rgba(0,0,0,0.5);
        border: 1px solid #dcdcdc;
    }
    
    .paper-doc h1, .paper-doc h2, .paper-doc h3 {
        color: #000;
        font-family: 'Times New Roman', serif !important;
        text-transform: none;
    }

    /* 6. Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        background-color: #1A1C24;
        border: 1px solid #333;
        border-bottom: none;
        color: #aaa;
        border-radius: 5px 5px 0 0;
    }
    .stTabs [aria-selected="true"] {
        background-color: var(--viksit-blue) !important;
        color: white !important;
        border-bottom: 2px solid var(--viksit-gold) !important;
    }
    
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# SECTION 4: EARTH ENGINE ANALYTICS CORE
# ==============================================================================


class GeoIntelligenceEngine:
    """
    Core Logic Class for handling all Geospatial Computations.
    This encapsulates GEE complexity away from the UI code.
    """

    def __init__(self, state_name: str, district_name: str, year: int):
        self.state = state_name
        self.district = district_name
        self.year = year
        self.start_date = f"{year}-01-01"
        self.end_date = f"{year}-12-31"
        self.roi = self._get_geometry()

    def _get_geometry(self):
        """
        Retrieves the geometry for the selected district using FAO GAUL.
        Corrects previous filter error.
        """
        gaul = ee.FeatureCollection("FAO/GAUL/2015/level2")

        # FIX: Chained filters (Implicit AND)
        district_geom = gaul.filter(ee.Filter.eq('ADM1_NAME', self.state))\
                            .filter(ee.Filter.eq('ADM2_NAME', self.district))

        return district_geom

    def compute_indices(self) -> Dict:
        """
        Computes all relevant spectral indices.
        Uses .select() to ensure reduceRegion works on specific bands.
        """
        # 1. Vegetation (MODIS NDVI) - 250m
        ndvi_img = ee.ImageCollection("MODIS/006/MOD13Q1")\
            .filterDate(self.start_date, self.end_date)\
            .filterBounds(self.roi)\
            .select('NDVI')\
            .mean()\
            .multiply(0.0001)\
            .clip(self.roi)

        # 2. Thermal (MODIS LST) - 1km
        lst_img = ee.ImageCollection("MODIS/061/MOD11A2")\
            .filterDate(self.start_date, self.end_date)\
            .filterBounds(self.roi)\
            .select('LST_Day_1km')\
            .mean()\
            .multiply(0.02)\
            .subtract(273.15)\
            .clip(self.roi)

        # 3. Rainfall (CHIRPS) - 5km
        rain_img = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")\
            .filterDate(self.start_date, self.end_date)\
            .filterBounds(self.roi)\
            .select('precipitation')\
            .sum()\
            .clip(self.roi)

        # 4. Night Lights (VIIRS) - 500m
        lights_img = ee.ImageCollection("NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG")\
            .filterDate(self.start_date, self.end_date)\
            .filterBounds(self.roi)\
            .select('avg_rad')\
            .mean()\
            .clip(self.roi)

        # 5. Topography (SRTM) - 90m
        srtm = ee.Image("CGIAR/SRTM90_V4").clip(self.roi)
        slope_img = ee.Terrain.slope(srtm)

        def reduce_region(image, band_name, scale=1000):
            try:
                val = image.reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=self.roi.geometry(),
                    scale=scale,
                    maxPixels=1e9,
                    bestEffort=True
                ).get(band_name).getInfo()
                return float(val) if val is not None else 0.0
            except:
                return 0.0

        stats = {
            "ndvi": reduce_region(ndvi_img, "NDVI"),
            "lst": reduce_region(lst_img, "LST_Day_1km"),
            "rainfall": reduce_region(rain_img, "precipitation", scale=5000),
            "night_lights": reduce_region(lights_img, "avg_rad"),
            "slope": reduce_region(slope_img, "slope")
        }

        return stats

    def get_layer_map_id(self, layer_name: str) -> Dict:
        """
        Returns the Tile URL and Vis Params.
        FIX: Added .select() calls to prevent multi-band palette errors.
        ADDED: LULC 10m Logic.
        """
        vis_params = {}
        img = None

        if layer_name == "Agro-Forestry (LULC 10m)":
            # ESA WorldCover 10m v200
            img = ee.ImageCollection(
                "ESA/WorldCover/v200").first().clip(self.roi)
            # Default visualization from the asset
            vis_params = {'bands': ['Map']}

        elif layer_name == "Vegetation (NDVI)":
            img = ee.ImageCollection("MODIS/006/MOD13Q1")\
                .filterDate(self.start_date, self.end_date)\
                .select('NDVI')\
                .mean().multiply(0.0001).clip(self.roi)
            vis_params = {'min': 0, 'max': 0.8, 'palette': [
                '#d73027', '#f46d43', '#fdae61', '#fee08b', '#d9ef8b', '#a6d96a', '#66bd63', '#1a9850']}

        elif layer_name == "Surface Temp (LST)":
            img = ee.ImageCollection("MODIS/061/MOD11A2")\
                .filterDate(self.start_date, self.end_date)\
                .select('LST_Day_1km')\
                .mean().multiply(0.02).subtract(273.15).clip(self.roi)
            vis_params = {'min': 20, 'max': 45, 'palette': [
                '#313695', '#74add1', '#e0f3f8', '#fdae61', '#f46d43', '#d73027', '#a50026']}

        elif layer_name == "Rainfall (CHIRPS)":
            img = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")\
                .filterDate(self.start_date, self.end_date)\
                .select('precipitation')\
                .sum().clip(self.roi)
            vis_params = {'min': 500, 'max': 2000, 'palette': [
                '#f7fbff', '#deebf7', '#c6dbef', '#9ecae1', '#6baed6', '#4292c6', '#2171b5', '#08519c', '#08306b']}

        elif layer_name == "Night Lights (Economic)":
            img = ee.ImageCollection("NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG")\
                .filterDate(self.start_date, self.end_date)\
                .select('avg_rad')\
                .mean().clip(self.roi)
            vis_params = {'min': 0, 'max': 60, 'palette': [
                'black', 'purple', 'magenta', 'orange', 'yellow', 'white']}

        # Get Map ID
        if img:
            return img.getMapId(vis_params)
        return None

# ==============================================================================
# SECTION 5: SOCIO-ECONOMIC & WOMEN'S EMPOWERMENT LOGIC
# ==============================================================================


class ViksitBharatPlanner:
    """
    Expert System Class.
    Takes raw satellite metrics and translates them into Policy, Schemes, and Job Roles.
    """

    def __init__(self, metrics: Dict):
        self.ndvi = metrics.get('ndvi', 0)
        self.lst = metrics.get('lst', 30)
        self.rain = metrics.get('rainfall', 1000)
        self.lights = metrics.get('night_lights', 0)
        self.slope = metrics.get('slope', 0)

    def calculate_nari_shakti_index(self) -> int:
        """
        Composite Index (0-100) representing the potential for women-led development.
        """
        base_score = 50
        agri_boost = self.ndvi * 30
        econ_boost = min(30, self.lights * 1.5)
        climate_penalty = max(0, (self.lst - 35) * 2)

        final_score = base_score + agri_boost + econ_boost - climate_penalty
        return int(max(0, min(100, final_score)))

    def get_recommended_roles(self) -> List[Tuple[str, str, str]]:
        roles = []
        if self.slope < 15 and self.ndvi > 0.35:
            roles.append(("Drone Pilot (Agri-Spraying)",
                         "Operate drones for fertilizer application in dense crop clusters.", "High"))
            roles.append(("Precision Farming Technician",
                         "Analyze crop health data for local farmers.", "High"))
        if self.lights > 15:
            roles.append(("E-Commerce Logistics Lead",
                         "Manage last-mile delivery for SHG products.", "High"))
            roles.append(("Digital Banking Sakhi",
                         "Financial inclusion agent for peri-urban areas.", "Medium"))
        elif self.lights > 5:
            roles.append(("Agri-Processing Unit Manager",
                         "Value addition for local produce (Pickles/Jams).", "High"))
        if self.rain < 900:
            roles.append(("Jal Sahi / Water Auditor",
                         "Monitor groundwater levels and manage community tanks.", "Critical"))
            roles.append(("Micro-Irrigation Consultant",
                         "Install drip/sprinkler systems.", "High"))
        if self.lst > 36:
            roles.append(
                ("Heat Stress Manager", "Coordinate shading and hydration for outdoor workers.", "Critical"))
        return roles

    def get_schemes(self) -> List[str]:
        schemes = ["NRLM (National Rural Livelihood Mission)"]
        if self.ndvi > 0.4:
            schemes.append("Mahila Kisan Sashaktikaran Pariyojana (MKSP)")
        if self.lights > 10:
            schemes.append("PM Vishwakarma Yojana (Artisans)")
            schemes.append("Mudra Yojana (Small Business Loans)")
        if self.rain < 800:
            schemes.append("PM Krishi Sinchayee Yojana (PMKSY)")
            schemes.append("Amrit Sarovar Mission")
        if self.ndvi > 0.5:
            schemes.append("Namo Drone Didi Scheme")
        return schemes

# ==============================================================================
# SECTION 6: UI RENDERING FUNCTIONS
# ==============================================================================


def render_sidebar():
    st.sidebar.markdown(f"""
    <div style="text-align: center; margin-bottom: 20px;">
        <h2 style="color: var(--viksit-saffron); margin:0;">NARI SHAKTI</h2>
        <p style="color: #666; font-size: 0.8rem;">Viksit Bharat Command Center</p>
    </div>
    """, unsafe_allow_html=True)

    st.sidebar.markdown("### 🗺️ Jurisdiction Select")
    selected_state = st.sidebar.selectbox(
        "State", sorted(list(INDIA_GEO_DATA.keys())))
    districts = sorted(INDIA_GEO_DATA[selected_state])
    selected_district = st.sidebar.selectbox("District", districts)

    st.sidebar.divider()

    st.sidebar.markdown("### 📅 Temporal Parameters")
    selected_year = st.sidebar.slider("Analysis Year", 2018, 2024, 2023)
    future_mode = st.sidebar.toggle("Activate 2047 Simulation", value=False)

    st.sidebar.divider()
    st.sidebar.info(f"Connected to Project: {PROJECT_ID}\n\nStatus: Online 🟢")

    return selected_state, selected_district, selected_year, future_mode


def render_header(state, district):
    st.markdown(f"""
    <div class="command-header">
        <div>
            <h1 class="header-title">{district.upper()} DISTRICT</h1>
            <div class="header-subtitle">STRATEGIC DEVELOPMENT DASHBOARD | {state.upper()}</div>
        </div>
        <div style="text-align: right;">
            <div class="status-badge status-live">● LIVE TELEMETRY</div>
            <div style="color: #888; font-size: 0.9rem; margin-top: 5px;">Satellites: MODIS, SENTINEL, VIIRS</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_kpi_row(metrics, score):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""
        <div class="metric-card" style="border-left: 4px solid var(--viksit-gold);">
            <div class="metric-label">Nari Shakti Index</div>
            <div class="metric-value" style="color: var(--viksit-gold);">{score}/100</div>
            <div class="metric-delta delta-pos">Development Potential</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        val = metrics['ndvi']
        st.markdown(f"""
        <div class="metric-card" style="border-left: 4px solid var(--viksit-green);">
            <div class="metric-label">Agri-Vitality (NDVI)</div>
            <div class="metric-value">{val:.2f}</div>
            <div class="metric-delta {'delta-pos' if val > 0.4 else 'delta-neg'}">{ 'Healthy' if val > 0.4 else 'Stress' }</div>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        val = metrics['rainfall']
        st.markdown(f"""
        <div class="metric-card" style="border-left: 4px solid var(--viksit-blue);">
            <div class="metric-label">Annual Rainfall</div>
            <div class="metric-value">{int(val)}<span style="font-size:1rem;">mm</span></div>
            <div class="metric-delta {'delta-neg' if val < 800 else 'delta-pos'}">{ 'Deficit' if val < 800 else 'Normal' }</div>
        </div>
        """, unsafe_allow_html=True)
    with c4:
        val = metrics['lst']
        st.markdown(f"""
        <div class="metric-card" style="border-left: 4px solid #e74c3c;">
            <div class="metric-label">Avg Temp (LST)</div>
            <div class="metric-value">{val:.1f}°C</div>
            <div class="metric-delta {'delta-neg' if val > 35 else 'delta-pos'}">{ 'High Heat' if val > 35 else 'Stable' }</div>
        </div>
        """, unsafe_allow_html=True)


def render_legend(layer_name):
    """
    Dynamically renders a color legend based on the selected layer.
    """
    if "LULC" in layer_name:
        st.markdown("""
        <div class="legend-box">
            <div style="font-weight:bold; margin-bottom:5px;">LULC Index (10m)</div>
            <div class="legend-item"><div class="color-box" style="background:#006400;"></div>Trees (Agro-Forestry)</div>
            <div class="legend-item"><div class="color-box" style="background:#ffbb22;"></div>Shrubland</div>
            <div class="legend-item"><div class="color-box" style="background:#ffff4c;"></div>Grassland</div>
            <div class="legend-item"><div class="color-box" style="background:#f096ff;"></div>Cropland</div>
            <div class="legend-item"><div class="color-box" style="background:#fa0000;"></div>Built-up</div>
            <div class="legend-item"><div class="color-box" style="background:#0064c8;"></div>Water</div>
        </div>
        """, unsafe_allow_html=True)
    elif "NDVI" in layer_name:
        st.markdown("""
        <div class="legend-box">
            <div style="font-weight:bold; margin-bottom:5px;">Veg Density Index</div>
            <div class="legend-item"><div class="color-box" style="background:#1a9850;"></div>Dense (Healthy)</div>
            <div class="legend-item"><div class="color-box" style="background:#fdae61;"></div>Moderate</div>
            <div class="legend-item"><div class="color-box" style="background:#d73027;"></div>Barren/Stressed</div>
        </div>
        """, unsafe_allow_html=True)
    elif "LST" in layer_name:
        st.markdown("""
        <div class="legend-box">
            <div style="font-weight:bold; margin-bottom:5px;">Temp Index (°C)</div>
            <div class="legend-item"><div class="color-box" style="background:#a50026;"></div>> 40°C (Extreme)</div>
            <div class="legend-item"><div class="color-box" style="background:#fdae61;"></div>30-40°C</div>
            <div class="legend-item"><div class="color-box" style="background:#313695;"></div>< 25°C (Cool)</div>
        </div>
        """, unsafe_allow_html=True)

# ==============================================================================
# SECTION 7: MAIN EXECUTION FLOW
# ==============================================================================


def main():
    state, district, year, is_future = render_sidebar()
    render_header(state, district)

    with st.spinner(f"🛰️ Establishing uplink... triangulating {district}, {state}..."):
        geo_engine = GeoIntelligenceEngine(state, district, year)
        try:
            metrics = geo_engine.compute_indices()
            if is_future:
                st.warning(
                    "⚠️ SIMULATION MODE ACTIVE: Projections for 2047 (+2.5°C, -10% Water)")
                metrics['lst'] += 2.5
                metrics['rainfall'] *= 0.90
                metrics['ndvi'] *= 0.85
            planner = ViksitBharatPlanner(metrics)
            ns_score = planner.calculate_nari_shakti_index()
        except Exception as e:
            st.error(
                f"Geo-Computation Error: {e}. Please try another district or year.")
            st.stop()

    render_kpi_row(metrics, ns_score)
    st.markdown("---")

    tab_overview, tab_roles, tab_map, tab_risk, tab_report = st.tabs([
        "📊 Command Dashboard",
        "👩‍💼 Jobs & Schemes",
        "🗺️ Geospatial Intel",
        "🚨 Climate Risk",
        "📄 Official Report"
    ])

    # --- TAB 1: DASHBOARD ---
    with tab_overview:
        c1, c2 = st.columns([2, 1])
        with c1:
            st.markdown("### 📈 Economic & Environmental Trends")
            years = list(range(2018, 2025))
            trend_gdp = [metrics['night_lights'] *
                         (1 + i*0.05) for i in range(len(years))]
            trend_veg = [metrics['ndvi'] * (1 + np.sin(i))
                         for i in range(len(years))]
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(go.Scatter(x=years, y=trend_gdp, name="Econ Activity", line=dict(
                color='#D4AF37')), secondary_y=False)
            fig.add_trace(go.Bar(x=years, y=trend_veg, name="Vegetation Health", marker=dict(
                color='#138808', opacity=0.3)), secondary_y=True)
            fig.update_layout(title="Growth vs Ecology Balance", template="plotly_dark",
                              height=400, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            st.markdown("### 🎯 Focus Areas")
            labels = ["Agriculture", "Industry", "Services", "Sustainability"]
            values = [metrics['ndvi']*100, metrics['night_lights']*2, 40, 60]
            fig_polar = go.Figure(data=go.Scatterpolar(
                r=values, theta=labels, fill='toself', line_color='#FF9933'))
            fig_polar.update_layout(polar=dict(radialaxis=dict(visible=True, range=[
                                    0, 100])), showlegend=False, template="plotly_dark", height=400, paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_polar, use_container_width=True)

    # --- TAB 2: JOBS & SCHEMES ---
    with tab_roles:
        c_r1, c_r2 = st.columns(2)
        roles = planner.get_recommended_roles()
        schemes = planner.get_schemes()
        with c_r1:
            st.markdown("### 👩‍🔧 Recommended Women's Cadres")
            for role, desc, priority in roles:
                color = "#e74c3c" if priority == "Critical" else "#f1c40f" if priority == "High" else "#3498db"
                st.markdown(f"""
                <div style="background: #222; padding: 15px; border-radius: 8px; margin-bottom: 10px; border-left: 5px solid {color};">
                    <h4 style="margin:0; color: white;">{role}</h4>
                    <p style="margin:5px 0 0 0; color: #aaa; font-size: 0.9rem;">{desc}</p>
                    <div style="text-align:right; font-size: 0.8rem; color: {color}; font-weight:bold;">PRIORITY: {priority.upper()}</div>
                </div>
                """, unsafe_allow_html=True)
        with c_r2:
            st.markdown("### 🏛️ Scheme Convergence")
            for s in schemes:
                st.markdown(f"✅ **{s}**")
            st.info(
                "💡 **Strategy:** Integrate SHGs with Drone Didi initiative to maximize 'Lakhpati Didi' conversion rates.")

    # --- TAB 3: MAP ---
    with tab_map:
        st.subheader(f"🗺️ District Geospatial Intelligence Map: {district}")
        st.caption("High-Resolution Satellite Telemetry for Land Use Planning")

        col_ctrl, col_m = st.columns([1, 4])

        with col_ctrl:
            layer_choice = st.radio("Select Intelligence Layer", [
                "Agro-Forestry (LULC 10m)",
                "Vegetation (NDVI)",
                "Surface Temp (LST)",
                "Rainfall (CHIRPS)",
                "Night Lights (Economic)"
            ])
            st.markdown("---")
            render_legend(layer_choice)

        with col_m:
            map_data = geo_engine.get_layer_map_id(layer_choice)
            if map_data:
                m = folium.Map(tiles="CartoDB dark_matter")
                folium.TileLayer(
                    tiles=map_data['tile_fetcher'].url_format,
                    attr='Google Earth Engine & ESA',
                    overlay=True,
                    name=layer_choice,
                    opacity=0.8
                ).add_to(m)
                try:
                    bounds = geo_engine.roi.geometry().bounds().getInfo()[
                        'coordinates'][0]
                    sw = [bounds[0][1], bounds[0][0]]
                    ne = [bounds[2][1], bounds[2][0]]
                    m.fit_bounds([sw, ne])
                except:
                    pass
                st_folium(m, width=1000, height=600)
            else:
                st.warning("Layer data unavailable.")

    # --- TAB 4: RISK ---
    with tab_risk:
        st.markdown("### 🚨 Disaster Resilience Center")
        risk_temp = "HIGH" if metrics['lst'] > 35 else "MODERATE" if metrics['lst'] > 30 else "LOW"
        risk_water = "CRITICAL" if metrics['rainfall'] < 600 else "STRESSED" if metrics['rainfall'] < 1000 else "SAFE"
        r1, r2 = st.columns(2)
        with r1:
            st.markdown(f"""
            <div style="text-align:center; padding: 20px; background: #330000; border-radius: 10px;">
                <h2 style="color: red;">HEAT RISK: {risk_temp}</h2>
                <p>Current Avg: {metrics['lst']:.1f}°C</p>
                <p><i>Impact: Reduced labor hours for outdoor women workers.</i></p>
            </div>
            """, unsafe_allow_html=True)
        with r2:
            st.markdown(f"""
            <div style="text-align:center; padding: 20px; background: #001a33; border-radius: 10px;">
                <h2 style="color: cyan;">WATER RISK: {risk_water}</h2>
                <p>Rainfall: {int(metrics['rainfall'])} mm</p>
                <p><i>Impact: Agri-yield variability. Shift to Millets recommended.</i></p>
            </div>
            """, unsafe_allow_html=True)

    # --- TAB 5: REPORT ---
    with tab_report:
        st.markdown("### 📄 District Strategy Brief")
        if st.button("Generate Official PDF-Ready Brief"):
            with st.spinner("Compiling Intelligence..."):
                time.sleep(2)
                report_html = f"""
                <div class="paper-doc">
                    <div style="text-align: center; border-bottom: 2px solid #000; margin-bottom: 20px; padding-bottom: 10px;">
                        <h2>VIKSIT BHARAT MISSION 2047</h2>
                        <h3>DISTRICT ACTION PLAN: {district.upper()}</h3>
                        <p><b>Date:</b> {datetime.date.today().strftime('%B %d, %Y')}</p>
                    </div>
                    <h4>1. EXECUTIVE SUMMARY</h4>
                    <p>The district of <b>{district}</b>, located in {state}, has been analyzed using satellite telemetry. 
                    The <b>Nari Shakti Index</b> is calculated at <b>{ns_score}/100</b>.</p>
                    <h4>2. KEY INDICATORS</h4>
                    <ul>
                        <li><b>Agriculture:</b> NDVI {metrics['ndvi']:.2f} ({ 'High Potential' if metrics['ndvi']>0.4 else 'Needs Restoration' })</li>
                        <li><b>Water Security:</b> {int(metrics['rainfall'])} mm Annual Rainfall</li>
                    </ul>
                    <h4>3. STRATEGIC INTERVENTIONS (WOMEN-LED)</h4>
                    <ul>
                        {''.join([f'<li><b>{r[0]}:</b> {r[1]}</li>' for r in roles])}
                    </ul>
                    <br><hr>
                    <div style="text-align:right;">
                        <p><i>Generated by AI Command Center<br>Project ID: {PROJECT_ID}</i></p>
                    </div>
                </div>
                """
                st.markdown(report_html, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
