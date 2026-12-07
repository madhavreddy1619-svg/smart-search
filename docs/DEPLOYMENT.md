# Deployment notes

## Local container deployment

Follow the root README. Compose creates a private PostgreSQL network and persistent catalog volume, a FastAPI backend, and an Nginx frontend. Only loopback port 5173 is exposed. Backend secrets enter at runtime through backend/.env; they are not build arguments.

## AWS EC2 — private demonstration deployed

- Select an appropriately sized Linux instance and configure Docker Engine and the Compose plugin.
- Use an IAM role and least-privilege permissions; never create root access keys or commit credentials.
- Clone the reviewed branch onto the instance. Configure runtime secrets privately and use a strong random database password.
- Run docker compose config --quiet and docker compose up --build -d.
- For a private demonstration, forward the loopback frontend port with SSH rather than opening database or backend ports publicly.
- For public deployment, configure a properly secured HTTPS reverse proxy/load balancer, domain, authentication and rate limits before exposing the application.
- Check health, logs, persistence and representative browser queries. Review costs, backups and shutdown/cleanup steps.

The owner deployed the application on an Ubuntu 24.04 LTS t3.small instance with 20 GiB gp3 storage. PostgreSQL and FastAPI reported healthy, Nginx served the frontend, GET /api/ returned the expected liveness response, and browser access through SSH port forwarding worked. An LLM-assisted search and an unrelated prompt-injection query were also reported working. The specific cloud provider used for the live classification and full regression/CI results have not been separately recorded.

To access the private demo, use your own current instance address and local SSH private key:

```bash
ssh -i /path/to/private-key.pem -N -L 5174:127.0.0.1:5173 ubuntu@YOUR_EC2_PUBLIC_IP
```

Then open http://localhost:5174. Do not commit the private key or runtime secrets. Stop the instance when not in use to conserve credits; EBS charges can continue, and the public IPv4 address may change on restart.

This is a private demo, not production infrastructure. AWS Bedrock quota/access remains unresolved and no Bedrock provider is configured. Existing direct providers remain independent of AWS.

## Public demo — Render (API) + Neon (database) + Vercel (frontend)

All three have free tiers. Secrets are entered in each dashboard, never committed.

1. **Database (Neon).** Sign in at neon.tech, create a project, and copy its PostgreSQL connection string. Render's own free PostgreSQL expires after 30 days, so Neon is used instead.
2. **API (Render).** In the Render dashboard choose New → Blueprint, connect this repository, and pick the branch to deploy. Render reads `render.yaml` and asks for:
   - `DATABASE_URL`: the Neon connection string.
   - `FRONTEND_ORIGIN`: `http://localhost:5173` for now; replace it with the Vercel URL after step 3.
   - `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`.
   On first start `bootstrap.py` creates the tables and seeds the catalog. Check that `https://<service>.onrender.com/` returns the running message.
3. **Frontend (Vercel).** Add New → Project, import this repository, set Root Directory to `frontend` (Vite is detected), add the environment variable `VITE_API_URL` set to the Render URL, and deploy.
4. **Connect them.** In Render, set `FRONTEND_ORIGIN` to the Vercel URL (no trailing slash; several origins may be comma-separated). Render redeploys automatically.

Cost guards for a public URL: each visitor gets `RATE_LIMIT_PER_MINUTE` searches per minute (HTTP 429 after that), and the whole service makes at most `DAILY_LLM_CALL_LIMIT` LLM provider calls per UTC day. Over the daily cap, searches keep working through the rule-based classifier. Both counters are in memory and reset on restart. Also set a monthly spending limit in the OpenAI and Anthropic consoles.

Render's free web service sleeps after about 15 minutes without traffic, so the first search after a quiet period can take close to a minute while it wakes.

## Rollback

Preserve .env files and the database volume. Stop containers with docker compose down (without -v). Revert to a reviewed Git commit or release and rebuild. Do not use destructive database commands as a routine rollback.
