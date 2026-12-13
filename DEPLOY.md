# ProofLE — Deployment guide (for the server admin)

Server: Hostinger KVM 8 · Domain: **https://proofle.elcdt.com**

## What goes on the server, and from where

| what | from | status |
|---|---|---|
| Model files (`/models/`) | bundle `proofle-models-v1.tar.gz` (sent separately, not in git: 93 MB) | **ready now** |
| Landing page (`/`) | `proofle-app` → `apps/landing` build | not built yet |
| Web app / PWA (`/app/`) | `proofle-app` → `apps/web` build | not built yet |
| API (`/api/`), worker, database | this repo (`proofle-server`) | not built yet |
| Admin dashboard (`/admin/`) | `proofle-app` → `apps/admin` build | not built yet |

`proofle-lab` is never deployed: it is only for tests and benchmarks.

## Final layout on the server
```
/srv/proofle/
├── models/                  ← step 3 (now)
│   └── v1/gector-roberta-base-5k/{model.int8.onnx, tokenizer.json, labels.json, verb-form-vocab.txt, ...}
├── www/
│   ├── landing/             ← apps/landing build   (later)
│   ├── app/                 ← apps/web build       (later)
│   └── admin/               ← apps/admin build     (later)
└── server/                  ← clone of proofle-server, run with Docker Compose (later)
```

## Step 1 — DNS
Add an **A record**: `proofle` → the server's IP address (in the DNS of `elcdt.com`).
Check: `dig +short proofle.elcdt.com` returns the server IP.

## Step 2 — Nginx + HTTPS
```bash
sudo apt install -y nginx certbot python3-certbot-nginx
sudo mkdir -p /srv/proofle/{models,www/landing,www/app,www/admin}
echo '<h1>ProofLE — coming soon</h1>' | sudo tee /srv/proofle/www/landing/index.html
sudo cp deploy/nginx/proofle.conf /etc/nginx/sites-available/proofle.conf
sudo ln -s /etc/nginx/sites-available/proofle.conf /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d proofle.elcdt.com
```

## Step 3 — Model files (can be done now)
```bash
# copy the bundle to the server first (scp / upload panel), then:
cd /tmp && tar -xzf proofle-models-v1.tar.gz
cd proofle-models-v1 && sha256sum -c SHA256SUMS        # every line must say OK
sudo mkdir -p /srv/proofle/models/v1
sudo cp -r gector-roberta-base-5k NOTICE.txt /srv/proofle/models/v1/
```
Check from any computer:
```bash
curl -I https://proofle.elcdt.com/models/v1/gector-roberta-base-5k/model.int8.onnx
# expect: HTTP/2 200, content-length: ~129 MB, cache-control: public, max-age=31536000, immutable
```
Models are versioned (`v1`, `v2`, ...): never overwrite a version; upload a new folder.
The app downloads the model once and keeps it on the device.

## Later steps (added as the code is written)
- Step 4: web app + landing page builds → `/srv/proofle/www/`
- Step 5: API, worker, PostgreSQL, Redis → Docker Compose in `/srv/proofle/server`
- Step 6: email (SPF / DKIM / DMARC records for the sending address)
- Step 7: backups of the database

## Licenses
The GECToR weights in the model bundle are licensed for **non-commercial use only**;
see `NOTICE.txt` in the bundle.
