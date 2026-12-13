# Tadqeeq — deployment guide (for the server admin)

Server: Hostinger KVM 8 · Domain: **https://tadqeeq.elcdt.com**

Each repo runs as **its own Docker container**:

| repo | container | port (server only) | serves | status |
|---|---|---|---|---|
| `tadqeeq-app` | `tadqeeq-web` | `127.0.0.1:8081` | landing page, web app, model files | **ready** (see its DEPLOY.md) |
| `tadqeeq-server` (this repo) | `tadqeeq-api` + database | `127.0.0.1:8000` | API: accounts, history, report verification | not written yet |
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
`deploy/nginx/tadqeeq.conf`: `/api/` → `127.0.0.1:8000`, everything else → `127.0.0.1:8081`.)

## Step 3 — the app container
Follow `DEPLOY.md` in the **tadqeeq-app** repo (clone + `docker compose up -d --build`).
Then open https://tadqeeq.elcdt.com — a "coming soon" page in Arabic, English and Turkish.

## Step 4 — this repo (later)
When the API is written, this repo gets its own `docker-compose.yml`
(API + PostgreSQL + Redis) and the same two commands:
`git clone ...` and `docker compose up -d --build`.

## Updating any repo
```bash
cd /opt/<repo> && git pull && docker compose up -d --build
```
