# Deployment Guide

**Product:** Autonomous AI Incident Response Platform  
**Version:** 0.1.0

---

## 1. Prerequisites

| Requirement | Version |
|-------------|---------|
| Docker Desktop / Docker Engine | 24+ |
| Docker Compose | v2 |
| Python (local dev only) | 3.13+ |
| Disk | ~2 GB for images + data |

Optional integrations:
- Prometheus reachable from containers
- Kubernetes kubeconfig (for K8s agent)
- GitHub, Slack, Jira API credentials
- OpenAI API key (or use mock LLM)

---

## 2. Quick Start (Docker Compose)

```bash
# Clone and enter project
cd incident

# Configure environment
cp .env.example .env
# Edit .env: set JWT_SECRET, OPENAI_API_KEY, integration tokens

# Start full stack
docker compose up --build -d

# Verify
curl http://localhost:8000/health
# {"status":"healthy"}

# Check services
docker compose ps
```

### Default Services

| Service | Port | Image |
|---------|------|-------|
| API | 8000 | Built from `Dockerfile` |
| PostgreSQL | 5432 | `pgvector/pgvector:pg17` |
| Redis | 6379 | `redis:7-alpine` |
| Worker | — | Same image as API, Celery command |

### Startup Sequence

1. `postgres` and `redis` health checks pass
2. `api` container runs `scripts/entrypoint.sh`:
   - `alembic upgrade head`
   - `python scripts/seed.py` (creates admin user)
   - `uvicorn incident.main:app --host 0.0.0.0 --port 8000`
3. `worker` starts after API is healthy

### Default Admin User

```
Email:    admin@incident.local
Password: admin123
```

**Change immediately in production.**

---

## 3. Environment Variables

Copy from `.env.example`. Critical production settings:

```bash
# Required
JWT_SECRET=<random-64-char-secret>
DATABASE_URL=postgresql+asyncpg://incident:incident@postgres:5432/incident

# Recommended
OPENAI_API_KEY=sk-...
ENVIRONMENT=production
LOG_LEVEL=INFO

# Integrations (optional)
PROMETHEUS_URL=http://prometheus:9090
KUBECONFIG=/path/to/kubeconfig
GITHUB_TOKEN=ghp_...
GITHUB_REPO=org/repo
SLACK_BOT_TOKEN=xoxb-...
SLACK_CHANNEL=#incidents
JIRA_URL=https://company.atlassian.net
JIRA_API_TOKEN=...
JIRA_PROJECT_KEY=INC
DOCS_PATH=/data/docs
```

Docker Compose overrides `DATABASE_URL` and Redis URLs to use service hostnames (`postgres`, `redis`).

---

## 4. Local Development (without Docker)

```bash
pip install -e ".[dev]"

# Start Postgres + Redis (Docker or local install)
docker compose up postgres redis -d

# Run migrations and seed
alembic upgrade head
python scripts/seed.py

# Start API
uvicorn incident.main:app --reload --port 8000

# Start worker (separate terminal)
celery -A incident.workers.celery_app worker --loglevel=info
```

### Sync Investigation Mode (testing)

```bash
export CELERY_EAGER=true
python -m pytest tests/e2e -v
```

---

## 5. Makefile Commands

```bash
make install    # pip install -e ".[dev]"
make test       # pytest with coverage
make lint       # ruff check
make up         # docker compose up --build -d
make down       # docker compose down
make migrate    # alembic upgrade head
make seed       # create admin user
```

---

## 6. Production Considerations

### 6.1 Security Checklist

- [ ] Set strong `JWT_SECRET`
- [ ] Restrict `CORS_ORIGINS` (not `*`)
- [ ] Use TLS termination (reverse proxy: nginx, Traefik, ALB)
- [ ] Rotate integration API tokens regularly
- [ ] Do not commit `.env` to version control
- [ ] Change default admin password
- [ ] Enable network policies between services

### 6.2 Scaling

| Component | Scale Strategy |
|-----------|----------------|
| API | Horizontal: multiple `api` replicas behind load balancer |
| Worker | Horizontal: `docker compose up --scale worker=3` |
| Postgres | Vertical or managed RDS with pgvector |
| Redis | Managed Redis or Sentinel for HA |

### 6.3 Persistence

| Volume | Data |
|--------|------|
| `postgres_data` | All application data + vectors |
| `./data/docs` | Runbook files (bind mount) |

**Backup:** Regular `pg_dump` of `incident` database.

### 6.4 Health Checks

| Endpoint | Use |
|----------|-----|
| `GET /health` | Liveness |
| `GET /ready` | Readiness |
| `GET /metrics` | Prometheus scraping |

### 6.5 Logging

Structured logs to stdout with `request_id`. Collect via Docker logging driver or sidecar (Fluentd, Promtail).

---

## 7. Kubernetes Deployment (Outline)

Not included in v1 manifests. Recommended approach:

1. Deploy PostgreSQL with pgvector (or use managed service)
2. Deploy Redis
3. Deploy API as Deployment + Service (port 8000)
4. Deploy Celery worker as separate Deployment
5. ConfigMap/Secret for environment variables
6. Ingress with TLS for API
7. Mount `DOCS_PATH` as PVC or sync from Git

---

## 8. Monitoring Integrations

### Prometheus Scrape Config

```yaml
scrape_configs:
  - job_name: incident-api
    static_configs:
      - targets: ['api:8000']
    metrics_path: /metrics
```

### Key Metrics

- `http_requests_total`
- `http_request_duration_seconds`
- `investigation_duration_seconds`
- `rag_search_total`

---

## 9. Troubleshooting

| Issue | Solution |
|-------|----------|
| `dockerDesktopLinuxEngine` not found | Start Docker Desktop |
| Migration fails | Check Postgres is healthy; `docker compose logs postgres` |
| Investigation stays queued | Check worker logs: `docker compose logs worker` |
| 401 on API | Login via `/api/v1/auth/token`; include Bearer token |
| OpenAI errors | Set `OPENAI_API_KEY` or rely on mock (unset key) |
| K8s agent empty | Mount valid kubeconfig or run in-cluster |
| pgvector extension error | Use `pgvector/pgvector:pg17` image |

### Useful Commands

```bash
docker compose logs -f api
docker compose logs -f worker
docker compose exec postgres psql -U incident -d incident
alembic current
alembic history
```

---

## 10. Upgrade Procedure

```bash
git pull
docker compose build
docker compose up -d
# Migrations run automatically on API startup via entrypoint.sh
```

For zero-downtime: run migrations separately before rolling API update.

---

## 11. References

- [API-SPEC.md](./API-SPEC.md)
- [ARD.md](./ARD.md)
- `.env.example`
- `docker-compose.yml`
- `Dockerfile`
