from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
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

# Load rates data
RATES_DATA = []
COUNTRIES = {}

def load_rates():
    global RATES_DATA, COUNTRIES
    rates_file = ROOT_DIR / 'rates.csv'
    if rates_file.exists():
        with open(rates_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                RATES_DATA.append({
                    'prefix': row.get('Prefix', ''),
                    'iso': row.get('ISO', ''),
                    'route_name': row.get('Named Route Name', ''),
                    'rate': float(row.get('New Rate', 0)),
                    'currency': row.get('Currency', 'USD'),
                    'status': row.get('Status', ''),
                    'effective_date': row.get('Effective Date', '')
                })
                # Build country list
                iso = row.get('ISO', '')
                route_name = row.get('Named Route Name', '')
                if iso and route_name:
                    country_name = route_name.split(' Fixed')[0].split(' Mobile')[0].split(' -')[0].strip()
                    if iso not in COUNTRIES:
                        COUNTRIES[iso] = country_name

load_rates()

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

class RateQuery(BaseModel):
    search: Optional[str] = None
    country: Optional[str] = None
    page: int = 1
    page_size: int = 50

# API Routes
@api_router.get("/")
async def root():
    return {"message": "CyberX Calls API", "status": "online"}

@api_router.get("/rates")
async def get_rates(search: Optional[str] = None, country: Optional[str] = None, page: int = 1, page_size: int = 50):
    filtered = RATES_DATA
    
    if search:
        search_lower = search.lower()
        filtered = [r for r in filtered if search_lower in r['route_name'].lower() or search_lower in r['prefix']]
    
    if country and country.lower() != 'all':
        filtered = [r for r in filtered if r['iso'] == country.upper()]
    
    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size
    
    return {
        "data": filtered[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }

@api_router.get("/countries")
async def get_countries():
    return {"countries": [{"iso": k, "name": v} for k, v in sorted(COUNTRIES.items(), key=lambda x: x[1])]}

@api_router.get("/rates/download")
async def download_rates():
    rates_file = ROOT_DIR / 'rates.csv'
    if rates_file.exists():
        return FileResponse(
            path=str(rates_file),
            filename="cyberx_rates.csv",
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
    return {
        "total_routes": len(RATES_DATA),
        "total_countries": len(COUNTRIES),
        "active_customers": "500+",
        "uptime": "99.9%"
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
