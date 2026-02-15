from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
import csv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="CyberX Calls API", description="VoIP Services API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Currency conversion rates (approximate - in production would use API)
CURRENCY_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "INR": 83.50
}

# Rate data storage
RATES_DATA = {
    "gold": [],
    "platinum": [],
    "silver": []
}
COUNTRIES = {}

# ISO to Country name mapping
ISO_COUNTRY_MAP = {
    "AB": "Abkhazia", "AC": "Ascension Island", "AD": "Andorra", "AE": "United Arab Emirates",
    "AF": "Afghanistan", "AG": "Antigua and Barbuda", "AI": "Anguilla", "AL": "Albania",
    "AM": "Armenia", "AN": "Netherlands Antilles", "AO": "Angola", "AQ": "Antarctica",
    "AR": "Argentina", "AS": "American Samoa", "AT": "Austria", "AU": "Australia",
    "AW": "Aruba", "AZ": "Azerbaijan", "BA": "Bosnia and Herzegovina", "BB": "Barbados",
    "BD": "Bangladesh", "BE": "Belgium", "BF": "Burkina Faso", "BG": "Bulgaria",
    "BH": "Bahrain", "BI": "Burundi", "BJ": "Benin", "BM": "Bermuda", "BN": "Brunei",
    "BO": "Bolivia", "BR": "Brazil", "BS": "Bahamas", "BT": "Bhutan", "BW": "Botswana",
    "BY": "Belarus", "BZ": "Belize", "CA": "Canada", "CD": "DR Congo", "CF": "Central African Republic",
    "CG": "Congo", "CH": "Switzerland", "CI": "Ivory Coast", "CK": "Cook Islands",
    "CL": "Chile", "CM": "Cameroon", "CN": "China", "CO": "Colombia", "CR": "Costa Rica",
    "CU": "Cuba", "CV": "Cape Verde", "CY": "Cyprus", "CZ": "Czech Republic",
    "DE": "Germany", "DJ": "Djibouti", "DK": "Denmark", "DM": "Dominica",
    "DO": "Dominican Republic", "DZ": "Algeria", "EC": "Ecuador", "EE": "Estonia",
    "EG": "Egypt", "ER": "Eritrea", "ES": "Spain", "ET": "Ethiopia", "FI": "Finland",
    "FJ": "Fiji", "FK": "Falkland Islands", "FM": "Micronesia", "FO": "Faroe Islands",
    "FR": "France", "GA": "Gabon", "GB": "United Kingdom", "GD": "Grenada",
    "GE": "Georgia", "GF": "French Guiana", "GH": "Ghana", "GI": "Gibraltar",
    "GL": "Greenland", "GM": "Gambia", "GN": "Guinea", "GP": "Guadeloupe",
    "GQ": "Equatorial Guinea", "GR": "Greece", "GT": "Guatemala", "GU": "Guam",
    "GW": "Guinea-Bissau", "GY": "Guyana", "HK": "Hong Kong", "HN": "Honduras",
    "HR": "Croatia", "HT": "Haiti", "HU": "Hungary", "ID": "Indonesia", "IE": "Ireland",
    "IL": "Israel", "IN": "India", "IQ": "Iraq", "IR": "Iran", "IS": "Iceland",
    "IT": "Italy", "JM": "Jamaica", "JO": "Jordan", "JP": "Japan", "KE": "Kenya",
    "KG": "Kyrgyzstan", "KH": "Cambodia", "KI": "Kiribati", "KM": "Comoros",
    "KN": "Saint Kitts and Nevis", "KP": "North Korea", "KR": "South Korea",
    "KW": "Kuwait", "KY": "Cayman Islands", "KZ": "Kazakhstan", "LA": "Laos",
    "LB": "Lebanon", "LC": "Saint Lucia", "LI": "Liechtenstein", "LK": "Sri Lanka",
    "LR": "Liberia", "LS": "Lesotho", "LT": "Lithuania", "LU": "Luxembourg",
    "LV": "Latvia", "LY": "Libya", "MA": "Morocco", "MC": "Monaco", "MD": "Moldova",
    "ME": "Montenegro", "MG": "Madagascar", "MH": "Marshall Islands", "MK": "North Macedonia",
    "ML": "Mali", "MM": "Myanmar", "MN": "Mongolia", "MO": "Macau", "MP": "Northern Mariana Islands",
    "MQ": "Martinique", "MR": "Mauritania", "MS": "Montserrat", "MT": "Malta",
    "MU": "Mauritius", "MV": "Maldives", "MW": "Malawi", "MX": "Mexico", "MY": "Malaysia",
    "MZ": "Mozambique", "NA": "Namibia", "NC": "New Caledonia", "NE": "Niger",
    "NF": "Norfolk Island", "NG": "Nigeria", "NI": "Nicaragua", "NL": "Netherlands",
    "NO": "Norway", "NP": "Nepal", "NR": "Nauru", "NU": "Niue", "NZ": "New Zealand",
    "OM": "Oman", "PA": "Panama", "PE": "Peru", "PF": "French Polynesia", "PG": "Papua New Guinea",
    "PH": "Philippines", "PK": "Pakistan", "PL": "Poland", "PM": "Saint Pierre and Miquelon",
    "PR": "Puerto Rico", "PS": "Palestine", "PT": "Portugal", "PW": "Palau",
    "PY": "Paraguay", "QA": "Qatar", "RE": "Reunion", "RO": "Romania", "RS": "Serbia",
    "RU": "Russia", "RW": "Rwanda", "SA": "Saudi Arabia", "SB": "Solomon Islands",
    "SC": "Seychelles", "SD": "Sudan", "SE": "Sweden", "SG": "Singapore", "SH": "Saint Helena",
    "SI": "Slovenia", "SK": "Slovakia", "SL": "Sierra Leone", "SM": "San Marino",
    "SN": "Senegal", "SO": "Somalia", "SR": "Suriname", "SS": "South Sudan",
    "ST": "Sao Tome and Principe", "SV": "El Salvador", "SX": "Sint Maarten",
    "SY": "Syria", "SZ": "Eswatini", "TC": "Turks and Caicos Islands", "TD": "Chad",
    "TG": "Togo", "TH": "Thailand", "TJ": "Tajikistan", "TK": "Tokelau", "TL": "East Timor",
    "TM": "Turkmenistan", "TN": "Tunisia", "TO": "Tonga", "TR": "Turkey", "TT": "Trinidad and Tobago",
    "TV": "Tuvalu", "TW": "Taiwan", "TZ": "Tanzania", "UA": "Ukraine", "UG": "Uganda",
    "UK": "United Kingdom", "US": "United States", "UY": "Uruguay", "UZ": "Uzbekistan",
    "VA": "Vatican City", "VC": "Saint Vincent and the Grenadines", "VE": "Venezuela",
    "VG": "British Virgin Islands", "VI": "US Virgin Islands", "VN": "Vietnam",
    "VU": "Vanuatu", "WF": "Wallis and Futuna", "WS": "Samoa", "XK": "Kosovo",
    "YE": "Yemen", "YT": "Mayotte", "ZA": "South Africa", "ZM": "Zambia", "ZW": "Zimbabwe"
}

def get_country_name(iso: str, route_name: str) -> str:
    """Extract country name from ISO code or route name"""
    if iso in ISO_COUNTRY_MAP:
        return ISO_COUNTRY_MAP[iso]
    # Fallback: extract from route name
    parts = route_name.split(' Fixed')[0].split(' Mobile')[0].split(' -')[0].strip()
    return parts

def adjust_rate(rate: float) -> float:
    """Increase rate by 45% if under $5, otherwise keep original"""
    if rate >= 5.0:
        return rate
    return round(rate * 1.45, 6)

def load_rate_file(filepath: Path, plan_name: str) -> List[dict]:
    """Load and process rate file with merging and rate adjustment"""
    rates = []
    merged = {}  # Key: (country_name, adjusted_rate) -> merged entry
    
    if not filepath.exists():
        return rates
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            iso = row.get('ISO', '')
            route_name = row.get('Named Route Name', '')
            original_rate = float(row.get('New Rate', 0))
            adjusted_rate = adjust_rate(original_rate)
            country_name = get_country_name(iso, route_name)
            
            # For merging: group by country and adjusted rate
            # Extract destination type (Fixed/Mobile/etc)
            dest_type = route_name
            
            entry = {
                'prefix': row.get('Prefix', ''),
                'iso': iso,
                'country_name': country_name,
                'route_name': route_name,
                'original_rate': original_rate,
                'rate': adjusted_rate,
                'currency': 'USD',
                'status': row.get('Status', ''),
                'effective_date': row.get('Effective Date', ''),
                'plan': plan_name
            }
            
            # Store in COUNTRIES for unique country list
            if iso and iso not in COUNTRIES:
                COUNTRIES[iso] = country_name
            
            rates.append(entry)
    
    return rates

def merge_rates(rates: List[dict]) -> List[dict]:
    """Merge entries with same country name and rate"""
    merged = {}
    
    for entry in rates:
        # Create key based on country, base destination type, and rate
        base_dest = entry['route_name'].split(' - ')[0].strip()  # e.g., "Afghanistan Mobile"
        key = (entry['country_name'], base_dest, entry['rate'])
        
        if key not in merged:
            merged[key] = entry.copy()
            merged[key]['prefixes'] = [entry['prefix']]
        else:
            # Merge prefixes
            if entry['prefix'] not in merged[key]['prefixes']:
                merged[key]['prefixes'].append(entry['prefix'])
    
    # Convert back to list and use first prefix as main
    result = []
    for entry in merged.values():
        entry['prefix'] = entry['prefixes'][0] if len(entry['prefixes']) == 1 else f"{entry['prefixes'][0]}+"
        entry['prefix_count'] = len(entry['prefixes'])
        del entry['prefixes']
        result.append(entry)
    
    return result

def load_all_rates():
    """Load all rate files"""
    global RATES_DATA, COUNTRIES
    
    # Load Gold rates
    gold_path = ROOT_DIR / 'rates_gold.csv'
    if gold_path.exists():
        raw_rates = load_rate_file(gold_path, 'gold')
        RATES_DATA['gold'] = merge_rates(raw_rates)
    
    # Load Platinum rates  
    platinum_path = ROOT_DIR / 'rates_platinum.csv'
    if platinum_path.exists():
        raw_rates = load_rate_file(platinum_path, 'platinum')
        RATES_DATA['platinum'] = merge_rates(raw_rates)
    
    # Load Silver rates
    silver_path = ROOT_DIR / 'rates_silver.csv'
    if silver_path.exists():
        raw_rates = load_rate_file(silver_path, 'silver')
        RATES_DATA['silver'] = merge_rates(raw_rates)
    
    # Also load legacy rates.csv if exists (for backward compatibility)
    legacy_path = ROOT_DIR / 'rates.csv'
    if legacy_path.exists() and not gold_path.exists():
        raw_rates = load_rate_file(legacy_path, 'gold')
        RATES_DATA['gold'] = merge_rates(raw_rates)

load_all_rates()

# Models
class ContactForm(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: EmailStr
    company: Optional[str] = None
    phone: Optional[str] = None
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ContactFormCreate(BaseModel):
    name: str
    email: EmailStr
    company: Optional[str] = None
    phone: Optional[str] = None
    message: str

class ReferralForm(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    referrer_name: str
    referrer_email: EmailStr
    referrer_company: Optional[str] = None
    referee_name: str
    referee_email: EmailStr
    referee_company: Optional[str] = None
    referee_phone: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "pending"

class ReferralFormCreate(BaseModel):
    referrer_name: str
    referrer_email: EmailStr
    referrer_company: Optional[str] = None
    referee_name: str
    referee_email: EmailStr
    referee_company: Optional[str] = None
    referee_phone: Optional[str] = None
    notes: Optional[str] = None

# API Routes
@api_router.get("/")
async def root():
    return {"message": "CyberX Calls API", "status": "online"}

@api_router.get("/rates")
async def get_rates(
    search: Optional[str] = None, 
    country: Optional[str] = None, 
    plan: Optional[str] = "gold",
    currency: Optional[str] = "USD",
    page: int = 1, 
    page_size: int = 50
):
    # Get rates for selected plan
    plan_key = plan.lower() if plan else "gold"
    if plan_key not in RATES_DATA:
        plan_key = "gold"
    
    filtered = RATES_DATA.get(plan_key, [])
    
    # Apply search filter
    if search:
        search_lower = search.lower()
        filtered = [r for r in filtered if 
                   search_lower in r['route_name'].lower() or 
                   search_lower in r['prefix'] or
                   search_lower in r['country_name'].lower()]
    
    # Apply country filter
    if country and country != "all":
        filtered = [r for r in filtered if r['iso'] == country.upper()]
    
    # Apply currency conversion
    currency_upper = currency.upper() if currency else "USD"
    conversion_rate = CURRENCY_RATES.get(currency_upper, 1.0)
    
    # Convert rates
    converted = []
    for r in filtered:
        entry = r.copy()
        entry['rate'] = round(r['rate'] * conversion_rate, 6)
        entry['original_rate'] = round(r['original_rate'] * conversion_rate, 6)
        entry['currency'] = currency_upper
        converted.append(entry)
    
    total = len(converted)
    start = (page - 1) * page_size
    end = start + page_size
    
    return {
        "data": converted[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "currency": currency_upper,
        "plan": plan_key
    }

@api_router.get("/countries")
async def get_countries():
    return {"countries": [{"iso": k, "name": v} for k, v in sorted(COUNTRIES.items(), key=lambda x: x[1])]}

@api_router.get("/currencies")
async def get_currencies():
    return {"currencies": [
        {"code": "USD", "symbol": "$", "name": "US Dollar"},
        {"code": "EUR", "symbol": "€", "name": "Euro"},
        {"code": "GBP", "symbol": "£", "name": "British Pound"},
        {"code": "INR", "symbol": "₹", "name": "Indian Rupee"}
    ]}

@api_router.get("/rates/download")
async def download_rates(plan: Optional[str] = "gold"):
    plan_key = plan.lower() if plan else "gold"
    file_map = {
        "gold": ROOT_DIR / 'rates_gold.csv',
        "platinum": ROOT_DIR / 'rates_platinum.csv',
        "silver": ROOT_DIR / 'rates_silver.csv'
    }
    
    rates_file = file_map.get(plan_key, file_map["gold"])
    if rates_file.exists():
        return FileResponse(
            path=str(rates_file),
            filename=f"cyberx_{plan_key}_rates.csv",
            media_type="text/csv"
        )
    raise HTTPException(status_code=404, detail="Rates file not found")

@api_router.post("/contact", response_model=ContactForm)
async def submit_contact(form: ContactFormCreate):
    contact = ContactForm(**form.model_dump())
    doc = contact.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.contacts.insert_one(doc)
    return contact

@api_router.get("/contact", response_model=List[ContactForm])
async def get_contacts():
    contacts = await db.contacts.find({}, {"_id": 0}).to_list(1000)
    for c in contacts:
        if isinstance(c['created_at'], str):
            c['created_at'] = datetime.fromisoformat(c['created_at'])
    return contacts

@api_router.post("/referral", response_model=ReferralForm)
async def submit_referral(form: ReferralFormCreate):
    referral = ReferralForm(**form.model_dump())
    doc = referral.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.referrals.insert_one(doc)
    return referral

@api_router.get("/referral", response_model=List[ReferralForm])
async def get_referrals():
    referrals = await db.referrals.find({}, {"_id": 0}).to_list(1000)
    for r in referrals:
        if isinstance(r['created_at'], str):
            r['created_at'] = datetime.fromisoformat(r['created_at'])
    return referrals

@api_router.get("/stats")
async def get_stats():
    total_routes = sum(len(rates) for rates in RATES_DATA.values())
    return {
        "total_routes": total_routes,
        "total_countries": len(COUNTRIES),
        "active_customers": "500+",
        "uptime": "99.9%"
    }

@api_router.get("/plans")
async def get_plans():
    return {
        "plans": [
            {"id": "silver", "name": "Silver IP Voice", "routes": len(RATES_DATA.get("silver", []))},
            {"id": "gold", "name": "Gold IP Voice", "routes": len(RATES_DATA.get("gold", []))},
            {"id": "platinum", "name": "Platinum IP Voice", "routes": len(RATES_DATA.get("platinum", []))}
        ]
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
