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

## Public demo — everything on Vercel

`vercel.json` deploys the whole app as one Vercel project using [Vercel Services](https://vercel.com/docs/services) (beta): the React frontend (`frontend/`, Vite) at `/`, and the FastAPI API (`backend/`) at `/api/...` as a serverless function. Because both share one domain, no CORS setup is needed. The frontend's production build calls `/api` (see `frontend/.env.production`).

1. **Import the repo.** In Vercel choose Add New → Project, import this repository, and leave Root Directory as the repository root. Vercel reads `vercel.json` and shows two services, `web` and `api`.
2. **Add the database.** In the project, open Storage → Create Database → Neon (Postgres), and connect it to the project. This sets `DATABASE_URL` for you. Neon's free plan does not expire.
3. **Add the API keys.** In Settings → Environment Variables add `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`. Optional: `OPENAI_MODEL` (default `gpt-5.6-luna`), `ANTHROPIC_MODEL` (default `claude-haiku-5-5`), `LLM_PROVIDER_ORDER`, `RATE_LIMIT_PER_MINUTE`, `DAILY_LLM_CALL_LIMIT`.
4. **Deploy** (or Redeploy, if the first build ran before the database was connected). The API's build step runs `bootstrap.py`, which creates the tables and seeds the demo catalog without touching existing rows. Check that `https://<project>.vercel.app/api/` returns the running message, then search on the home page. Popular searches and plain product or brand names are answered by the rules on purpose; only queries the rules cannot place (for example "what do I need for a kid's science fair") go to the LLM, and the results bar then shows the provider.

Cost guards for a public URL: each visitor gets `RATE_LIMIT_PER_MINUTE` searches per minute (default 20; HTTP 429 after that), and the whole app makes at most `DAILY_LLM_CALL_LIMIT` LLM provider calls per UTC day (default 300). Over the daily cap, searches keep working through the rule-based classifier. The counters are stored in the database (`usage_counters`, visitor addresses hashed) so they hold across serverless instances. If the database cannot be reached, the rate limit lets searches through and the LLM budget switches AI off. Also set a monthly spending limit in the OpenAI and Anthropic consoles.

The first request after a quiet period starts a cold function and can take a few seconds. An LLM call can take up to 30 seconds per provider, well within Vercel's function time limit.

## Rollback

Preserve .env files and the database volume. Stop containers with docker compose down (without -v). Revert to a reviewed Git commit or release and rebuild. Do not use destructive database commands as a routine rollback.
