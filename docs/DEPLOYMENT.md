# Landing website deployment

## Role in the complete stack

```text
/            -> this repository's React build
/api/        -> this repository's FastAPI service on 127.0.0.1:8000
/portal/     -> Cyberxportal Angular build
/portal-api/ -> Cyberxportal NestJS service on 127.0.0.1:3000
/mbilling/   -> separately installed MagnusBilling PHP application
```

The landing backend is separate from the NestJS portal API even where some functions overlap.

## Requirements

- A supported Linux VPS with Apache and HTTPS
- Node.js 20+ and Yarn 1.x
- Python 3.11+ and virtualenv support
- MongoDB reachable through a private/local address if account/contact data requires it
- An installed and tested MagnusBilling instance if Magnus-backed endpoints are enabled

## Install

```bash
mkdir -p /var/www/apps
cd /var/www/apps
git clone https://github.com/iamhemantkumawat/CyberXwebsite.git landing-website
```

### Backend

```bash
cd /var/www/apps/landing-website/backend
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
cp .env.example .env
chmod 600 .env
```

Set unique secrets and use local/private service URLs. When Magnus is on the same VPS:

```text
MAGNUS_PUBLIC_URL=http://127.0.0.1/mbilling
MONGO_URL=mongodb://127.0.0.1:27017
CORS_ORIGINS=https://example.com
```

Test locally:

```bash
.venv/bin/uvicorn server:app --host 127.0.0.1 --port 8000
curl -i http://127.0.0.1:8000/api/
```

Create `/etc/systemd/system/cyberx-landing-backend.service`:

```ini
[Unit]
Description=CyberX Landing FastAPI backend
After=network.target mongod.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/var/www/apps/landing-website/backend
EnvironmentFile=/var/www/apps/landing-website/backend/.env
ExecStart=/var/www/apps/landing-website/backend/.venv/bin/uvicorn server:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
chown -R www-data:www-data /var/www/apps/landing-website/backend
systemctl daemon-reload
systemctl enable --now cyberx-landing-backend
```

### Frontend

Set `frontend/.env` from the example. Production should normally use:

```text
REACT_APP_BACKEND_URL=/api
```

Build:

```bash
cd /var/www/apps/landing-website/frontend
yarn install --frozen-lockfile
yarn build
```

Apache serves `/var/www/apps/landing-website/frontend/build` as the main `DocumentRoot` and proxies `/api/`:

```apache
DocumentRoot /var/www/apps/landing-website/frontend/build

ProxyPass /api/ http://127.0.0.1:8000/api/
ProxyPassReverse /api/ http://127.0.0.1:8000/api/

<Directory /var/www/apps/landing-website/frontend/build>
    Require all granted
    Options -Indexes
    RewriteEngine On
    RewriteCond %{REQUEST_FILENAME} !-f
    RewriteCond %{REQUEST_FILENAME} !-d
    RewriteRule . /index.html [L]
</Directory>
```

Run `apache2ctl configtest` before reloading Apache.

## API behavior

The FastAPI application mounts its router with `/api`. Main endpoints include:

- `/api/rates`, `/api/countries`, `/api/currencies`, `/api/rates/download`
- `/api/stats`, `/api/plans`
- `/api/auth/login`, `/api/auth/signup`
- `/api/user/balance`, `/api/user/sip`, `/api/user/cdr`, `/api/user/webrtc-config`
- `/api/payment/create`, `/api/payment/webhook`, `/api/payment/history`
- `/api/contact`, `/api/referral`

Magnus calls are made server-side using `MAGNUS_API_KEY`, `MAGNUS_API_SECRET` and `MAGNUS_PUBLIC_URL`. The browser must never receive those values.

## Verification

```bash
systemctl status cyberx-landing-backend
curl -i http://127.0.0.1:8000/api/
curl -i https://example.com/api/
curl -I https://example.com/
journalctl -u cyberx-landing-backend --since today
```

Test rate filtering/downloads, contact submission and any enabled login/payment flows. A browser redirect does not prove a payment; only a verified, idempotently handled gateway webhook may finalize it.

## Secret remediation

If a credential-bearing `.env` has been committed:

1. Rotate all values immediately at their providers.
2. Stop tracking the files and use the examples.
3. Decide whether Git history must be rewritten; coordinate this because history rewriting affects every clone.
4. Check logs and provider audit trails for misuse.

Do not paste old values into issues, commits or documentation.
