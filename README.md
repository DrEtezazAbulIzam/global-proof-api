# ProofLE — Server

Backend for ProofLE, deployed on the Hostinger KVM 8 server at
`https://proofle.elcdt.com/api`.

## Planned layout
```
api/          FastAPI: accounts, email verification, password reset, devices,
              history sync, report registration and /verify (QR)
worker/       queue (Redis) for level 3-4 checks with a local LLM (llama.cpp)
migrations/   PostgreSQL schema
deploy/       Docker Compose, Nginx, HTTPS, and setup notes for the server admin
```

**Deployment: see [DEPLOY.md](DEPLOY.md).**

## Privacy
Levels 1-2 run on the user's device; the PDF does not leave it. The server
stores report metadata only. A PDF is uploaded for levels 3-4 only with the
user's explicit consent and is deleted after the report is produced.
