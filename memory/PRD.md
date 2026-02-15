# CyberX Calls - VoIP Services Website PRD

## Original Problem Statement
Build a website for CyberX Calls - a VoIP company providing VoIP/SIP accounts, hosted PBX, and A-Z voice termination routes with multiple plans (Silver, Gold, Platinum, Call Center IP Voice). The site should include:
- Call rates page for 235+ countries
- Referral program (50% credit)
- Contact form with Telegram integration
- Modern light theme with red accents
- Mobile responsive and SEO friendly
- All signups redirect to portal.cyberxcalls.com

## User Personas
1. **VoIP Resellers** - Need competitive wholesale rates
2. **Call Centers** - Require specialized routes for high CPM/low ACD traffic
3. **Telecom Companies** - Looking for reliable A-Z termination
4. **Small Businesses** - Need affordable international calling

## Core Requirements (Static)
- Modern responsive landing page
- Rates page with search/filter (53,000+ routes, 235 countries)
- Pricing plans display (Silver, Gold, Platinum, Call Center)
- Referral form with 50% credit program
- Contact form
- Legal pages (About, FAQ, Terms, Privacy)
- Telegram integration for support
- Login/Signup redirects to portal.cyberxcalls.com

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Framer Motion + Shadcn/UI
- **Backend**: FastAPI + MongoDB
- **Assets**: Custom logo (logo.png), favicon (favicon.ico)
- **Data**: CSV rate file loaded at startup (53,573 routes)

## What's Been Implemented (December 2025)

### Backend APIs
- GET /api/stats - Returns platform statistics
- GET /api/rates - Paginated rates with search/filter
- GET /api/countries - List of 235 countries
- GET /api/rates/download - CSV download
- POST /api/contact - Contact form submission
- GET /api/contact - List contacts
- POST /api/referral - Referral form submission
- GET /api/referral - List referrals

### Frontend Pages
1. **Home** - Hero, stats, services, why choose us, CTA
2. **Rates** - Searchable/filterable table with pagination (50 per page)
3. **Pricing** - Silver, Gold, Platinum, Call Center plans
4. **Referral** - Form with 50% credit info
5. **Contact** - Form + contact methods (email, phone, Telegram)
6. **About** - Company story, values, stats
7. **FAQ** - Categorized questions with accordion
8. **Terms** - Terms of service
9. **Privacy** - Privacy policy

### Features
- Responsive design (desktop/tablet/mobile)
- Framer Motion animations
- Outfit + Inter fonts
- Red accent (#DC2626) + Slate dark (#0F172A) theme
- Telegram button (t.me/cyberx007)
- Download CSV functionality
- Country filter dropdown
- Search by prefix/destination

## Prioritized Backlog

### P0 (Critical) - DONE
- ✅ Landing page with all sections
- ✅ Rates page with full functionality
- ✅ All legal pages
- ✅ Contact/Referral forms
- ✅ Mobile responsiveness

### P1 (High Priority) - Future
- Rate comparison calculator
- Country-specific rate pages for SEO
- Email notifications for form submissions

### P2 (Nice to Have) - Future
- Multi-language support
- Rate change alerts
- API documentation for developers
- Blog/News section

## Next Tasks
1. Consider adding rate alerts subscription
2. Add country-specific landing pages for SEO
3. Implement email notifications via SMTP
4. Add testimonials/case studies section
