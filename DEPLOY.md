# Global-Proof — deployment guide (for the server admin)

Server: Hostinger KVM 8 · Domains: **https://global-proof.elcdt.com** (site, app, API) and **https://global-proof-admin.elcdt.com** (administration)

Three repositories run on the server, each as **its own Docker container(s)**:

| repo | containers | port (server only) | serves |
|---|---|---|---|
| `global-proof-api` (this repo) | `global-proof-api` (with LanguageTool, GROBID and the checker inside), `global-proof-worker`, `global-proof-llm`, `global-proof-db` (PostgreSQL) | `127.0.0.1:8000` | API: accounts, devices, reports, statistics, support, admin, score settings, levels 3-4; public `/verify/` page |
| `global-proof-web` | `global-proof-web` | `127.0.0.1:8081` | public site, web version of the app, model files |
| `global-proof-dashboard` | `global-proof-dashboard` | `127.0.0.1:8082` | administration site |

Not deployed: `global-proof-app` (code + Android/iPhone builds on GitHub) and `global-proof-lab` (tests).

The server's own Nginx receives both domains and forwards them to the right container.
Steps 1 and 2 are done **once**.

## Step 1 — DNS (once)
Add two **A records** → the server's IP (in the DNS of `elcdt.com`): `global-proof` and `global-proof-admin` (one level only: the free Cloudflare certificate covers `*.elcdt.com`, not `*.global-proof.elcdt.com`).
Check: `dig +short global-proof.elcdt.com` and `dig +short global-proof-admin.elcdt.com` return the server IP.

## Step 2 — Nginx + HTTPS on the server (once)
```bash
sudo apt install -y nginx certbot python3-certbot-nginx
sudo cp deploy/nginx/global-proof.conf /etc/nginx/sites-available/global-proof.conf
sudo ln -s /etc/nginx/sites-available/global-proof.conf /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d global-proof.elcdt.com -d global-proof-admin.elcdt.com
```
(If the server already uses another reverse proxy, the only rules needed are in
`deploy/nginx/global-proof.conf`: on both domains `/api/` → `127.0.0.1:8000/` (prefix removed);
main domain `/verify/` → `127.0.0.1:8000`, everything else → `127.0.0.1:8081`; admin domain everything else → `127.0.0.1:8082`.)

## Step 3 — web and dashboard containers
- **global-proof-web:** follow its `DEPLOY.md` (clone **with** `--recurse-submodules`, then `docker compose up -d --build`).
  Then open https://global-proof.elcdt.com — the site in Arabic (`/`), English (`/en/`) and Turkish (`/tr/`); the app is at `/app/`.
- **global-proof-dashboard:** follow its `DEPLOY.md` (clone, `docker compose up -d --build`).
  Then open https://global-proof-admin.elcdt.com and sign in with the `ADMIN_EMAIL` account.

## Step 4 — this repo (API + database)
```bash
git clone https://github.com/DrEtezazAbulIzam/global-proof-api.git /opt/global-proof-api
cd /opt/global-proof-api
cp .env.example .env
nano .env        # fill POSTGRES_PASSWORD, SECRET_KEY (openssl rand -base64 48), ADMIN_EMAIL, SMTP_*
docker compose up -d --build
curl http://127.0.0.1:8000/health     # -> {"ok":true}
```
- The database lives in the Docker volume `global-proof-db` (kept across updates).
- **Administrator account** (there is no sign-up for the administrator, in the app or the dashboard):
  put the owner's e-mail and password in `.env`, then `docker compose up -d`:
  ```
  ADMIN_EMAIL=...
  ADMIN_PASSWORD=...        # at least 10 characters
  ```
  The account is created on start, ready at once (no confirmation e-mail, no approval). She signs in at
  `https://global-proof-admin.elcdt.com`. An existing account is never overwritten from `.env`; to change the
  password later, use "forgot password", or run `docker compose exec api python -m app.admin`.
  The app refuses sign-up with `ADMIN_EMAIL`. More administrators: dashboard → Users → make administrator.
- Existing databases are updated automatically on start (new columns are added; nothing is removed).
- API documentation: https://global-proof.elcdt.com/api/docs
- The first start also **downloads the AI model for levels 3-4 (about 4.7 GB)** into the volume
  the project folder `models/`; this happens once and can take a while. Follow it with `docker compose logs -f model-init`.
  Until it finishes, levels 1-2 work normally and the app shows levels 3-4 as unavailable.

### Where the models are (nothing to copy by hand)
| model | used for | where | how it gets there |
|---|---|---|---|
| Qwen2.5-7B-Instruct (Q4_K_M, ~4.7 GB, Apache-2.0) | advanced analysis: contextual grammar (level 2), levels 3-4 | inside this project: `models/model.gguf` | downloaded automatically by `model-init` on the first `docker compose up` |
| GECToR + tokenizer (~130 MB) | levels 1-2 on the server whenever the device is online (`checker/`, inside the API container), and on the device offline | inside the global-proof-web image: `/usr/share/nginx/html/models/v1/` (served at `/models/v1/`) | built from `models/global-proof-models-v1.tar.gz` in global-proof-web |

If the server cannot download from huggingface.co, download the file elsewhere and copy it in:
```bash
cp Qwen2.5-7B-Instruct-Q4_K_M.gguf models/model.gguf
docker compose up -d          # model-init sees the file and skips the download
```
The file name must be exactly `model.gguf`. Check: `docker compose logs model-init` → "model already present" or "done".

### Advanced analysis (AI) — nothing to configure
| container | role |
|---|---|
| `global-proof-llm` | the model (Qwen2.5-7B-Instruct, Apache-2.0) served by llama.cpp, reachable only inside Docker |
| `global-proof-worker` | takes one job at a time from the queue, so the server is never overloaded |

- Only the text of a document is sent (never the PDF), and it is deleted as soon as the job ends.
- With the advanced analysis the model also checks grammar that needs the meaning of the text (tense, prepositions,
  singular/plural by sense); these appear with level 2.
- Memory: about 6 GB while working. CPU: `LLM_THREADS` in `.env` (default 6 of the 8 cores).
- Speed on the KVM 8: roughly 5–10 seconds per paragraph; a 25-page document takes several minutes,
  shown to the user as progress. Jobs are processed one after another.
- Check: `curl http://127.0.0.1:8000/style/health` → `{"available":true}`.
- Quality check of the contextual grammar on the real model: `docker compose exec worker python -m app.selftest`
  (9 errors the device cannot find; prints which ones the model caught and the time per paragraph).

## Step 5 — email (once)
The emails (confirm email, reset password, account approved) are sent from the owner's Gmail
`etezazizam44@gmail.com`. Everything is already in `.env.example`; only one value is missing:

1. The owner turns on 2-Step Verification in her Google account and creates an **App password**
   at https://myaccount.google.com/apppasswords (name: Global-Proof). Google shows 16 letters.
2. She gives you those 16 letters. Put them in `.env` (no spaces):
   ```
   SMTP_PASSWORD=abcdefghijklmnop
   ```
   All the other `SMTP_*` lines are already filled from `.env.example`.
3. `docker compose up -d`, then test: register a new account on the site; the confirmation email must
   arrive. If not: `docker compose logs api | grep -i smtp`.

No DNS records are needed for Gmail. Gmail sends about 500 emails a day; to send from
`no-reply@elcdt.com` later, change the `SMTP_*` lines to the Hostinger mailbox and add SPF, DKIM and DMARC
records for `elcdt.com`. Without `SMTP_PASSWORD` the API still works, but emails are only written to the
log (`docker compose logs api`) and nobody can confirm an account.

## Backups
```bash
docker exec global-proof-db pg_dump -U globalproof globalproof | gzip > /root/backups/global-proof-$(date +%F).sql.gz
```
(add to cron daily). The server never stores documents, only report data.

## Mobile apps
The Android APK is built on GitHub (global-proof-app → Actions → **Android app**); see `MOBILE.md` in global-proof-app.
The API already accepts the apps' origins (`https://localhost`, `capacitor://localhost`) in `CORS_ORIGINS`.

## Updating
```bash
cd /opt/global-proof-api       && git pull && docker compose up -d --build
cd /opt/global-proof-dashboard && git pull && docker compose up -d --build
cd /opt/global-proof-web       && git pull --recurse-submodules && git submodule update --init && docker compose up -d --build
```


## Android app updates (no Google Play needed)
Every signed Android build on GitHub uploads its APK to this server; installed apps then show a notification
and an "Update now" dialog, and the new version installs over the old one.
1. In `.env`: `APP_UPLOAD_TOKEN=<the token the owner gives you>` (the same value is saved on GitHub as the
   `APP_UPLOAD_TOKEN` secret of global-proof-app). Then `docker compose up -d`.
2. Nginx: the `location = /api/app-release` block in `deploy/nginx/global-proof.conf` allows the large upload
   (300 MB). Copy it into the server's Nginx config if you keep your own, then `nginx -t && systemctl reload nginx`.
   With Cloudflare in front, uploads up to 100 MB pass on the free plan (the APK is far smaller).
3. The APK is kept in the Docker volume `global-proof-releases` (only the latest version, about 30 MB; the older one is deleted automatically).
Check: `curl https://global-proof.elcdt.com/api/app/latest` shows the latest version after a build.


## Grammar rules (LanguageTool)

LanguageTool (LGPL-2.1, unmodified) is part of the API image: its jars are in `languagetool/lib` (the server
cannot reach Maven Central), and the `api` container starts it beside the API on 127.0.0.1:8010 (start-api.sh). Nothing to do on a normal
`docker compose up -d --build`. Check: `curl -s 127.0.0.1:8000/rules/health` → `{"available": true}` (about a
minute after the worker starts). If it is unavailable, `docker compose exec api cat /tmp/languagetool.log` shows why. Memory:
`LANGUAGETOOL_MEMORY` in `.env` (default 2g).

## The library (users' checked files)

Every checked file and its saved check are kept per account in the `global-proof-library` volume (`/library` in the api container), so every device of the account sees them. Back it up with the database. `LIBRARY_MAX_MB` (default 60) limits one PDF.

## GROBID (the structure of a paper)

GROBID 0.9.1 (CRF models, CPU only, up to 3 GB of memory: `GROBID_MEMORY`) is inside the API image, from `grobid/parts` in this repository (built by the "GROBID bundle" workflow, nothing downloaded on the server). It reads the structure of each PDF: prose paragraphs, authors, affiliations, references, captions. The app proofreads only the prose. `GET /api/zones/health` says whether it is up; if it is not, the app uses its own filters.

## Word files (.docx, .doc)

The app accepts Word files too: it sends the file to `POST /api/convert/pdf` (signed-in users), the API converts it
to PDF with LibreOffice Writer (headless, `libreoffice-writer-nogui`) inside the API container, and the app then works
on that PDF exactly as on an uploaded PDF. The image carries fonts metrically compatible with Word's (Carlito =
Calibri, Caladea = Cambria, Liberation = Times New Roman/Arial/Courier New), DejaVu and Amiri (Arabic), so pages break
where they break in Word. This adds roughly 350–450 MB to the API image; nothing else to install or configure, and no
new container (a normal `docker compose up -d --build` is enough; the build needs the Debian package mirrors).

- Nothing is kept: each conversion has its own temporary folder and LibreOffice profile, deleted afterwards.
- One conversion at a time per API process (two processes): `CONVERT_JOBS` (default 1). A call waits up to
  `CONVERT_WAIT` seconds (default 120) for a free converter, and a conversion is stopped after `CONVERT_TIMEOUT`
  seconds (default 90). Size limit: `CHECK_MAX_MB` (default 40), within Nginx's `client_max_body_size 50m`.
- A normal paper converts in a few seconds. For very long documents under load, raise `proxy_read_timeout` for
  `/api/` in Nginx (default 60 s).
- Check: `curl -s 127.0.0.1:8000/convert/health` → `{"available": true}`.
