# CyberX website agent guide

## Scope

- `frontend/` is the React landing site served at `/`.
- `backend/` is the FastAPI landing API served externally at `/api/` and internally on `127.0.0.1:8000`.
- Customer portal work belongs in `iamhemantkumawat/Cyberxportal`.
- MagnusBilling PHP/Asterisk work does not belong in this repository.

## Invariants

1. Production frontend uses relative `/api` URLs so browser requests stay on the public HTTPS origin.
2. Uvicorn binds to localhost; Apache is the public entry point.
3. Magnus, JWT, gateway and Mongo credentials are server-only.
4. Rate CSV changes must preserve expected columns and be checked through `/api/rates` and `/api/rates/download`.
5. Never commit `.env`; update `.env.example` when adding configuration.

## Validation

```bash
cd frontend && yarn install --frozen-lockfile && yarn build
cd ../backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest ../tests
```

Review `docs/DEPLOYMENT.md` before changing Apache, systemd or production paths.
