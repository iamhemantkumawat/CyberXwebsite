# CyberX Calls - VoIP Services Website & Portal PRD

## Original Problem Statement
Build a website for CyberX Calls - a VoIP company with:
1. Marketing landing page with rates, pricing, referral program
2. Full user portal with Magnus Billing integration
3. Features: Login/Signup, SIP accounts, CDR, WebRTC Softphone, Crypto recharge

## User Personas
1. **VoIP Resellers** - Need wholesale rates and SIP trunks
2. **Call Centers** - Require specialized routes and CDR tracking
3. **Telecom Companies** - Looking for reliable A-Z termination
4. **Individual Users** - Need affordable international calling

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Framer Motion + Shadcn/UI
- **Backend**: FastAPI + MongoDB + Magnus Billing API
- **Payments**: OxaPay Crypto Gateway
- **SIP**: WebRTC with sip.cyberxcalls.com

## What's Been Implemented (February 2025)

### Landing Website
- ✅ Home page with hero, services, stats, CTA
- ✅ Rates page with 235+ countries, plan tabs, currency conversion
- ✅ Pricing page (Silver, Gold, Platinum, Call Center plans)
- ✅ Referral program page (50% credit)
- ✅ Contact page with form
- ✅ About, FAQ, Terms, Privacy pages

### Rate Features
- ✅ 3 rate plans loaded (Silver, Gold, Platinum CSV files)
- ✅ Country flag emojis before country names
- ✅ Rates increased by 45% (except >$5)
- ✅ Currency conversion (USD, EUR, GBP, INR)
- ✅ Merged entries with same country/rate
- ✅ Download CSV functionality

### User Portal (/portal/*)
- ✅ Login/Signup with Magnus Billing authentication
- ✅ Dashboard with balance, stats, recent calls
- ✅ SIP Accounts management (view, create)
- ✅ Call History (CDR) with pagination
- ✅ Recharge via OxaPay crypto payment
- ✅ WebRTC Softphone with dial pad

### API Endpoints
- POST /api/auth/login - Magnus authentication
- POST /api/auth/signup - Create Magnus user
- GET /api/user/balance - Get credit balance
- GET /api/user/sip - List SIP accounts
- POST /api/user/sip - Create SIP account
- GET /api/user/cdr - Call detail records
- POST /api/payment/create - OxaPay invoice
- GET /api/rates - Rate data with filters
- GET /api/countries - Country list

## Test Credentials
- Username: hemantpc
- Password: 112233

## Integration Details
- Magnus API Key: c3a15b37-5164-47ee-bea1-4ac81baa3e49
- Magnus URL: http://78.46.196.219/portal/
- SIP Domain: sip.cyberxcalls.com
- OxaPay: Sandbox mode

## Prioritized Backlog

### P1 (High Priority) - Future
- Real OxaPay merchant key for production
- Full WebRTC SIP.js integration
- Email notifications for payments

### P2 (Nice to Have)
- Rate change alerts
- Multi-language support
- Advanced CDR analytics

## Next Tasks
1. Configure real OxaPay merchant key
2. Complete SIP.js WebRTC integration with actual SIP server
3. Add payment confirmation notifications
