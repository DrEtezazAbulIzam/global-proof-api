# Tadqeeq — deployment guide (for the server admin)

Server: Hostinger KVM 8 · Domain: **https://tadqeeq.elcdt.com**

Each repo runs as **its own Docker container**:

| repo | container | port (server only) | serves | status |
|---|---|---|---|---|
| `tadqeeq-app` | `tadqeeq-web` | `127.0.0.1:8081` | landing page, web app, model files | **ready** (see its DEPLOY.md) |
| `tadqeeq-server` (this repo) | `tadqeeq-api` + `tadqeeq-db` (PostgreSQL) | `127.0.0.1:8000` | API: accounts, devices, history, support, admin; public `/verify/` page | **ready** |
| `tadqeeq-lab` | — | — | never deployed (tests only) | — |

The server's own Nginx receives `https://tadqeeq.elcdt.com` and forwards it
to the right container. Steps 1 and 2 are done **once**.

## Step 1 — DNS (once)
Add an **A record** `tadqeeq` → the server's IP (in the DNS of `elcdt.com`).
Check: `dig +short tadqeeq.elcdt.com` returns the server IP.

## Step 2 — Nginx + HTTPS on the server (once)
```bash
sudo apt install -y nginx certbot python3-certbot-nginx
sudo cp deploy/nginx/tadqeeq.conf /etc/nginx/sites-available/tadqeeq.conf
sudo ln -s /etc/nginx/sites-available/tadqeeq.conf /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d tadqeeq.elcdt.com
```
(If the server already uses another reverse proxy, the only rules needed are in
`deploy/nginx/tadqeeq.conf`: `/api/` → `127.0.0.1:8000/` (prefix removed), `/verify/` → `127.0.0.1:8000`,
everything else → `127.0.0.1:8081`.)

## Step 3 — the app container
Follow `DEPLOY.md` in the **tadqeeq-app** repo (clone + `docker compose up -d --build`).
Then open https://tadqeeq.elcdt.com — a "coming soon" page in Arabic, English and Turkish.

## Step 4 — this repo (API + database)
```bash
git clone https://github.com/DrEtezazAbulIzam/tadqeeq-server.git /opt/tadqeeq-server
cd /opt/tadqeeq-server
cp .env.example .env
nano .env        # fill POSTGRES_PASSWORD, SECRET_KEY (openssl rand -base64 48), ADMIN_EMAIL, SMTP_*
docker compose up -d --build
curl http://127.0.0.1:8000/health     # -> {"ok":true}
```
- The database lives in the Docker volume `tadqeeq-db` (kept across updates).
- The account registered with `ADMIN_EMAIL` becomes the administrator.
- API documentation: https://tadqeeq.elcdt.com/api/docs

## Step 5 — email (once)
Confirmation and password-reset emails need a sending mailbox, e.g. `no-reply@elcdt.com`
(Hostinger email). Put its SMTP details in `.env`, then add these DNS records for `elcdt.com`
so the emails do not land in spam: **SPF**, **DKIM** (both shown in the Hostinger email panel)
and **DMARC**: `TXT _dmarc  "v=DMARC1; p=none; rua=mailto:<admin mailbox>"`.
Without SMTP settings the API still works, but emails are only written to the log
(`docker compose logs api`).

## Backups
```bash
docker exec tadqeeq-db pg_dump -U tadqeeq tadqeeq | gzip > /root/backups/tadqeeq-$(date +%F).sql.gz
```
(add to cron daily). The server never stores documents, only report data.

## Updating any repo
```bash
cd /opt/<repo> && git pull && docker compose up -d --build
```
