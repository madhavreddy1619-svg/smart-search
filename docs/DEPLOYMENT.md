# Deployment notes

## Local container deployment

Follow the root README. Compose creates a private PostgreSQL network and persistent catalog volume, a FastAPI backend, and an Nginx frontend. Only loopback port 5173 is exposed. Backend secrets enter at runtime through backend/.env; they are not build arguments.

## AWS EC2 — proposed deployment, not yet executed

- Select an appropriately sized Linux instance and configure Docker Engine and the Compose plugin.
- Use an IAM role and least-privilege permissions; never create root access keys or commit credentials.
- Clone the reviewed branch onto the instance. Configure runtime secrets privately and use a strong random database password.
- Run docker compose config --quiet and docker compose up --build -d.
- For a private demonstration, forward the loopback frontend port with SSH rather than opening database or backend ports publicly.
- For public deployment, configure a properly secured HTTPS reverse proxy/load balancer, domain, authentication and rate limits before exposing the application.
- Check health, logs, persistence and representative browser queries. Review costs, backups and shutdown/cleanup steps.

The Compose setup is a local prototype, not production infrastructure. Cloud deployment has not been performed. AWS Bedrock quota/access remains unresolved and no Bedrock provider is configured. Existing direct providers remain independent of AWS.

## Rollback

Preserve .env files and the database volume. Stop containers with docker compose down (without -v). Revert to a reviewed Git commit or release and rebuild. Do not use destructive database commands as a routine rollback.
