from fastapi import FastAPI, APIRouter, HTTPException, Request, Depends
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import csv
import hashlib
import hmac
import httpx
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Magnus Billing Configuration
MAGNUS_API_KEY = os.environ.get('MAGNUS_API_KEY', '')
MAGNUS_API_SECRET = os.environ.get('MAGNUS_API_SECRET', '')
MAGNUS_PUBLIC_URL = os.environ.get('MAGNUS_PUBLIC_URL', 'http://78.46.196.219/portal/')

# OxaPay Configuration
OXAPAY_MERCHANT_KEY = os.environ.get('OXAPAY_MERCHANT_KEY', '')

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'cyberx-secret-key-2025')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Create the main app
app = FastAPI(title="CyberX Calls API", description="VoIP Services API")
api_router = APIRouter(prefix="/api")
security = HTTPBearer(auto_error=False)

# Currency conversion rates
CURRENCY_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "INR": 83.50
}

# Rate data storage
RATES_DATA = {"gold": [], "platinum": [], "silver": []}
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

# ============= MAGNUS BILLING SERVICE =============
class MagnusService:
    """Service for Magnus Billing API integration"""
    
    def __init__(self):
        self.base_url = MAGNUS_PUBLIC_URL.rstrip('/')
        self.api_key = MAGNUS_API_KEY
        self.api_secret = MAGNUS_API_SECRET
    
    def _generate_nonce(self) -> str:
        """Generate nonce for request"""
        import time
        mt = time.time()
        return f"{int(mt)}{str(mt).split('.')[1][:6]}"
    
    def _generate_signature(self, data: dict) -> str:
        """Generate HMAC-SHA512 signature"""
        from urllib.parse import urlencode
        form_data = urlencode(data)
        return hmac.new(
            self.api_secret.encode(),
            form_data.encode(),
            hashlib.sha512
        ).hexdigest()
    
    async def _make_request(self, module: str, action: str, data: dict = {}) -> Dict[str, Any]:
        """Make authenticated request to Magnus API"""
        try:
            nonce = self._generate_nonce()
            request_data = {
                "module": module,
                "action": action,
                "nonce": nonce,
                **data
            }
            
            signature = self._generate_signature(request_data)
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                from urllib.parse import urlencode
                url = f"{self.base_url}/index.php/{module}/{action}"
                
                response = await client.post(
                    url,
                    content=urlencode(request_data),
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Key": self.api_key,
                        "Sign": signature,
                        "User-Agent": "Mozilla/4.0 (compatible; MagnusBilling Python bot)"
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    # Magnus API returns rows for read actions even when success is false
                    has_data = result.get("rows") or result.get("success")
                    return {"success": has_data, "data": result}
                
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            logging.error(f"Magnus API error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def login(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user with Magnus Billing"""
        try:
            # First, get user by username
            filter_data = '[{"type":"string","field":"username","value":"' + username + '","comparison":"eq"}]'
            
            result = await self._make_request("user", "read", {
                "filter": filter_data
            })
            
            if result.get("success") and result.get("data", {}).get("rows"):
                user = result["data"]["rows"][0]
                stored_password = user.get("password", "")
                
                # Check password (Magnus can store plain text or MD5)
                password_match = False
                if stored_password == password:
                    password_match = True
                else:
                    # Try MD5 hash
                    password_hash = hashlib.md5(password.encode()).hexdigest()
                    if stored_password == password_hash:
                        password_match = True
                
                if password_match:
                    return {
                        "success": True,
                        "user_id": str(user.get("id")),
                        "username": user.get("username"),
                        "credit": float(user.get("credit", 0)),
                        "id_group": user.get("id_group"),
                        "id_plan": user.get("id_plan")
                    }
            
            return {"success": False, "error": "Invalid credentials"}
                
        except Exception as e:
            logging.error(f"Magnus login error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_user_balance(self, user_id: str) -> Dict[str, Any]:
        """Get user balance from Magnus"""
        try:
            result = await self._make_request("user", "read", {"id": user_id})
            
            if result.get("success") and result.get("data", {}).get("rows"):
                user = result["data"]["rows"][0]
                return {
                    "success": True,
                    "credit": float(user.get("credit", 0)),
                    "username": user.get("username")
                }
            
            return {"success": False, "error": "User not found"}
                
        except Exception as e:
            logging.error(f"Magnus balance error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_sip_accounts(self, user_id: str) -> Dict[str, Any]:
        """Get SIP accounts for user"""
        try:
            filter_data = [{
                "type": "string",
                "field": "id_user",
                "value": user_id,
                "comparison": "eq"
            }]
            
            result = await self._make_request("sip", "read", {
                "filter": str(filter_data).replace("'", '"')
            })
            
            if result.get("success"):
                return {
                    "success": True,
                    "accounts": result.get("data", {}).get("rows", []),
                    "total": result.get("data", {}).get("count", 0)
                }
            
            return {"success": False, "error": "Failed to fetch SIP accounts"}
                
        except Exception as e:
            logging.error(f"Magnus SIP error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def create_sip_account(self, user_id: str, sip_name: str, sip_secret: str) -> Dict[str, Any]:
        """Create new SIP account"""
        try:
            result = await self._make_request("sip", "save", {
                "id": 0,
                "id_user": user_id,
                "name": sip_name,
                "secret": sip_secret,
                "host": "dynamic",
                "context": "billing"
            })
            
            if result.get("success"):
                return {
                    "success": True,
                    "sip_id": result.get("data", {}).get("id"),
                    "message": "SIP account created"
                }
            
            return {"success": False, "error": result.get("data", {}).get("msg", "Failed to create SIP account")}
                
        except Exception as e:
            logging.error(f"Magnus SIP create error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_cdrs(self, user_id: str, page: int = 1, limit: int = 50) -> Dict[str, Any]:
        """Get Call Detail Records"""
        try:
            filter_data = [{
                "type": "string",
                "field": "id_user",
                "value": user_id,
                "comparison": "eq"
            }]
            
            start = (page - 1) * limit
            result = await self._make_request("call", "read", {
                "start": start,
                "limit": limit,
                "filter": str(filter_data).replace("'", '"')
            })
            
            if result.get("success"):
                return {
                    "success": True,
                    "cdrs": result.get("data", {}).get("rows", []),
                    "total": result.get("data", {}).get("count", 0)
                }
            
            return {"success": False, "error": "Failed to fetch CDRs"}
                
        except Exception as e:
            logging.error(f"Magnus CDR error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def add_credit(self, user_id: str, amount: float, description: str = "Crypto Recharge") -> Dict[str, Any]:
        """Add credit to user account"""
        try:
            result = await self._make_request("refill", "save", {
                "id": 0,
                "id_user": user_id,
                "credit": amount,
                "description": description,
                "refill_type": 0,
                "payment": 1
            })
            
            if result.get("success"):
                return {
                    "success": True,
                    "message": f"Added ${amount} credit"
                }
            
            return {"success": False, "error": "Failed to add credit"}
                
        except Exception as e:
            logging.error(f"Magnus credit error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def signup(self, username: str, password: str, email: str, plan_id: str = "1") -> Dict[str, Any]:
        """Create new user in Magnus"""
        try:
            import random
            callingcard_pin = str(random.randint(100000, 999999))
            
            result = await self._make_request("user", "save", {
                "id": 0,
                "username": username,
                "password": password,
                "email": email,
                "id_plan": plan_id,
                "id_group": 3,  # Default customer group
                "active": 1,
                "firstname": username,
                "lastname": "",
                "credit": 0,
                "callingcard_pin": callingcard_pin
            })
            
            if result.get("success"):
                return {
                    "success": True,
                    "user_id": result.get("data", {}).get("id"),
                    "message": "Account created successfully"
                }
            
            return {"success": False, "error": result.get("data", {}).get("msg", "Failed to create account")}
                
        except Exception as e:
            logging.error(f"Magnus signup error: {str(e)}")
            return {"success": False, "error": str(e)}

magnus_service = MagnusService()

# ============= JWT HELPER FUNCTIONS =============
def create_jwt_token(user_data: dict) -> str:
    """Create JWT token for authenticated user"""
    payload = {
        **user_data,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_jwt_token(token: str) -> Optional[dict]:
    """Decode and verify JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[dict]:
    """Get current authenticated user from JWT"""
    if not credentials:
        return None
    
    token = credentials.credentials
    payload = decode_jwt_token(token)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    return payload

# ============= RATE LOADING FUNCTIONS =============
def get_country_name(iso: str, route_name: str) -> str:
    if iso in ISO_COUNTRY_MAP:
        return ISO_COUNTRY_MAP[iso]
    parts = route_name.split(' Fixed')[0].split(' Mobile')[0].split(' -')[0].strip()
    return parts

def adjust_rate(rate: float) -> float:
    if rate >= 5.0:
        return rate
    return round(rate * 1.45, 6)

def load_rate_file(filepath: Path, plan_name: str) -> List[dict]:
    rates = []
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
            
            if iso and iso not in COUNTRIES:
                COUNTRIES[iso] = country_name
            
            rates.append(entry)
    
    return rates

def merge_rates(rates: List[dict]) -> List[dict]:
    merged = {}
    
    for entry in rates:
        base_dest = entry['route_name'].split(' - ')[0].strip()
        key = (entry['country_name'], base_dest, entry['rate'])
        
        if key not in merged:
            merged[key] = entry.copy()
            merged[key]['prefixes'] = [entry['prefix']]
        else:
            if entry['prefix'] not in merged[key]['prefixes']:
                merged[key]['prefixes'].append(entry['prefix'])
    
    result = []
    for entry in merged.values():
        entry['prefix'] = entry['prefixes'][0] if len(entry['prefixes']) == 1 else f"{entry['prefixes'][0]}+"
        entry['prefix_count'] = len(entry['prefixes'])
        del entry['prefixes']
        result.append(entry)
    
    return result

def load_all_rates():
    global RATES_DATA, COUNTRIES
    
    for plan in ['gold', 'platinum', 'silver']:
        path = ROOT_DIR / f'rates_{plan}.csv'
        if path.exists():
            raw_rates = load_rate_file(path, plan)
            RATES_DATA[plan] = merge_rates(raw_rates)
    
    # Legacy fallback
    legacy_path = ROOT_DIR / 'rates.csv'
    if legacy_path.exists() and not (ROOT_DIR / 'rates_gold.csv').exists():
        raw_rates = load_rate_file(legacy_path, 'gold')
        RATES_DATA['gold'] = merge_rates(raw_rates)

load_all_rates()

# ============= PYDANTIC MODELS =============
class LoginRequest(BaseModel):
    username: str
    password: str

class SignupRequest(BaseModel):
    username: str
    password: str
    email: EmailStr
    plan_id: str = "1"

class CreateSIPRequest(BaseModel):
    sip_name: str
    sip_secret: str

class RechargeRequest(BaseModel):
    amount: float = Field(..., gt=0)
    currency: str = "USD"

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

# ============= PUBLIC API ROUTES =============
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
    plan_key = plan.lower() if plan else "gold"
    if plan_key not in RATES_DATA:
        plan_key = "gold"
    
    filtered = RATES_DATA.get(plan_key, [])
    
    if search:
        search_lower = search.lower()
        filtered = [r for r in filtered if 
                   search_lower in r['route_name'].lower() or 
                   search_lower in r['prefix'] or
                   search_lower in r['country_name'].lower()]
    
    if country and country != "all":
        filtered = [r for r in filtered if r['iso'] == country.upper()]
    
    currency_upper = currency.upper() if currency else "USD"
    conversion_rate = CURRENCY_RATES.get(currency_upper, 1.0)
    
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
            {"id": "1", "name": "Silver IP Voice", "routes": len(RATES_DATA.get("silver", [])), "description": "Price-oriented routes"},
            {"id": "2", "name": "Gold IP Voice", "routes": len(RATES_DATA.get("gold", [])), "description": "Quality-focused retail routes"},
            {"id": "3", "name": "Platinum IP Voice", "routes": len(RATES_DATA.get("platinum", [])), "description": "Tier 1 premium routes"}
        ]
    }

# ============= AUTH ROUTES =============
@api_router.post("/auth/login")
async def login(request: LoginRequest):
    """Login with Magnus Billing credentials"""
    result = await magnus_service.login(request.username, request.password)
    
    if result.get("success"):
        # Create JWT token
        token = create_jwt_token({
            "user_id": result.get("user_id"),
            "username": result.get("username"),
            "credit": result.get("credit", 0)
        })
        
        return {
            "success": True,
            "token": token,
            "user": {
                "id": result.get("user_id"),
                "username": result.get("username"),
                "credit": result.get("credit", 0)
            }
        }
    
    raise HTTPException(status_code=401, detail=result.get("error", "Invalid credentials"))

@api_router.post("/auth/signup")
async def signup(request: SignupRequest):
    """Create new account in Magnus Billing"""
    result = await magnus_service.signup(
        request.username, 
        request.password, 
        request.email, 
        request.plan_id
    )
    
    if result.get("success"):
        return {
            "success": True,
            "message": "Account created successfully. Please login.",
            "user_id": result.get("user_id")
        }
    
    raise HTTPException(status_code=400, detail=result.get("error", "Failed to create account"))

# ============= PROTECTED USER ROUTES =============
@api_router.get("/user/balance")
async def get_user_balance(user: dict = Depends(get_current_user)):
    """Get current user balance"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await magnus_service.get_user_balance(user.get("user_id"))
    
    if result.get("success"):
        return result
    
    raise HTTPException(status_code=400, detail=result.get("error"))

@api_router.get("/user/sip")
async def get_sip_accounts(user: dict = Depends(get_current_user)):
    """Get user's SIP accounts"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await magnus_service.get_sip_accounts(user.get("user_id"))
    
    if result.get("success"):
        return result
    
    raise HTTPException(status_code=400, detail=result.get("error"))

@api_router.post("/user/sip")
async def create_sip_account(request: CreateSIPRequest, user: dict = Depends(get_current_user)):
    """Create new SIP account"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await magnus_service.create_sip_account(
        user.get("user_id"),
        request.sip_name,
        request.sip_secret
    )
    
    if result.get("success"):
        return result
    
    raise HTTPException(status_code=400, detail=result.get("error"))

@api_router.get("/user/cdr")
async def get_cdr(page: int = 1, limit: int = 50, user: dict = Depends(get_current_user)):
    """Get user's call detail records"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await magnus_service.get_cdrs(user.get("user_id"), page, limit)
    
    if result.get("success"):
        return result
    
    raise HTTPException(status_code=400, detail=result.get("error"))

@api_router.get("/user/webrtc-config")
async def get_webrtc_config(user: dict = Depends(get_current_user)):
    """Get WebRTC/SIP configuration for softphone"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Get user's SIP accounts
    sip_result = await magnus_service.get_sip_accounts(user.get("user_id"))
    
    sip_accounts = []
    if sip_result.get("success") and sip_result.get("accounts"):
        for acc in sip_result.get("accounts", []):
            sip_accounts.append({
                "username": acc.get("name"),
                "domain": "sip.cyberxcalls.com",
                "wss_server": "wss://sip.cyberxcalls.com:8089/ws"
            })
    
    return {
        "sip_domain": "sip.cyberxcalls.com",
        "wss_server": "wss://sip.cyberxcalls.com:8089/ws",
        "stun_servers": ["stun:stun.l.google.com:19302"],
        "accounts": sip_accounts
    }

# ============= PAYMENT ROUTES =============
@api_router.post("/payment/create")
async def create_payment(request: RechargeRequest, user: dict = Depends(get_current_user)):
    """Create crypto payment invoice with OxaPay"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    if request.amount < 10:
        raise HTTPException(status_code=400, detail="Minimum recharge amount is $10")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # OxaPay invoice creation
            payload = {
                "merchant": OXAPAY_MERCHANT_KEY,
                "amount": request.amount,
                "currency": request.currency,
                "lifeTime": 60,  # 60 minutes
                "callbackUrl": f"{os.environ.get('REACT_APP_BACKEND_URL', '')}/api/payment/webhook",
                "orderId": f"recharge_{user.get('user_id')}_{uuid.uuid4().hex[:8]}",
                "description": f"CyberX Calls Recharge - {user.get('username')}"
            }
            
            response = await client.post(
                "https://api.oxapay.com/merchants/request",
                json=payload
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('result') == 100:
                    # Store payment in DB
                    payment_doc = {
                        "id": str(uuid.uuid4()),
                        "user_id": user.get("user_id"),
                        "username": user.get("username"),
                        "amount": request.amount,
                        "currency": request.currency,
                        "track_id": result.get("trackId"),
                        "pay_link": result.get("payLink"),
                        "status": "pending",
                        "created_at": datetime.now(timezone.utc).isoformat()
                    }
                    await db.payments.insert_one(payment_doc)
                    
                    return {
                        "success": True,
                        "track_id": result.get("trackId"),
                        "pay_link": result.get("payLink"),
                        "amount": request.amount
                    }
            
            raise HTTPException(status_code=400, detail="Failed to create payment")
            
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Payment creation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Payment service error")

@api_router.post("/payment/webhook")
async def payment_webhook(request: Request):
    """Handle OxaPay payment webhook"""
    try:
        body = await request.json()
        
        track_id = body.get("trackId")
        status = body.get("status")
        
        if status == "Paid":
            # Find payment in DB
            payment = await db.payments.find_one({"track_id": track_id})
            
            if payment and payment.get("status") == "pending":
                # Add credit to Magnus
                result = await magnus_service.add_credit(
                    payment.get("user_id"),
                    payment.get("amount"),
                    f"Crypto recharge - {track_id}"
                )
                
                # Update payment status
                await db.payments.update_one(
                    {"track_id": track_id},
                    {"$set": {"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()}}
                )
                
                logging.info(f"Payment completed: {track_id} - ${payment.get('amount')}")
        
        return {"status": "ok"}
        
    except Exception as e:
        logging.error(f"Webhook error: {str(e)}")
        return {"status": "error"}

@api_router.get("/payment/history")
async def get_payment_history(user: dict = Depends(get_current_user)):
    """Get user's payment history"""
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    payments = await db.payments.find(
        {"user_id": user.get("user_id")},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return {"payments": payments}

# ============= CONTACT & REFERRAL ROUTES =============
@api_router.post("/contact", response_model=ContactForm)
async def submit_contact(form: ContactFormCreate):
    contact = ContactForm(**form.model_dump())
    doc = contact.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.contacts.insert_one(doc)
    return contact

@api_router.post("/referral", response_model=ReferralForm)
async def submit_referral(form: ReferralFormCreate):
    referral = ReferralForm(**form.model_dump())
    doc = referral.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.referrals.insert_one(doc)
    return referral

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
