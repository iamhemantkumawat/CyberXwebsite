# CyberX Calls landing website

This repository owns the public CyberX Calls marketing site:

- `frontend/`: React 19/CRACO application served at `/`.
- `backend/`: FastAPI application bound to `127.0.0.1:8000` and exposed by Apache at `/api/`.
- Rate CSV files: source data used by the public rate endpoints/downloads.

It does not contain the Angular customer portal, NestJS portal API or MagnusBilling. Those live in `iamhemantkumawat/Cyberxportal` and the separately installed MagnusBilling application.

## Production mapping

```text
https://cyberxcalls.com/       -> frontend/build
https://cyberxcalls.com/api/   -> http://127.0.0.1:8000/api/
```

## Build and deployment

Read [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the full fresh-VPS procedure.

Frontend:

```bash
cd frontend
yarn install --frozen-lockfile
yarn build
```

Backend:

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/uvicorn server:app --host 127.0.0.1 --port 8000
```

## API scope

The public FastAPI backend serves rates, countries, currencies, plans, contact/referral endpoints and landing-site account/payment functions. It can call Magnus using the same signed API concept as the portal, but it is a separate service and must use server-only credentials.

## Security warning

Never commit `backend/.env` or `frontend/.env`. If a real `.env` was ever committed, removing the current file is not sufficient: rotate every exposed credential and, where required, purge it from Git history. Use `.env.example` for names and placeholders only.
