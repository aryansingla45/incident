# Infrastructure Setup Guide

This document lists everything you must configure **outside the codebase** to run the Incident Response Platform in production. The application enforces these requirements when `ENVIRONMENT=production` or `ENVIRONMENT=staging`.

---

## Quick start checklist

| Step | Required for prod | Section |
|------|-------------------|---------|
| PostgreSQL 17 + pgvector | Yes | [Database](#1-database-postgresql--pgvector) |
| Redis | Yes | [Redis](#2-redis) |
| OpenAI API key | Yes | [OpenAI](#3-openai) |
| JWT secret (32+ chars) | Yes | [Auth](#4-authentication--first-admin) |
| GCP Logging **or** Loki | Yes | [Logs](#5-cloud-logging) |
| GitHub token + repo | Yes | [GitHub](#6-github-deployments--git) |
| Prometheus | Recommended | [Prometheus](#7-prometheus) |
| Kubernetes access | Recommended | [Kubernetes](#8-kubernetes) |
| Slack | Recommended | [Slack](#9-slack) |
| Jira | Optional | [Jira](#10-jira) |
| Runbook docs volume | Recommended | [RAG docs](#11-runbook-documentation-rag) |
| CORS origins | Yes | [Deploy](#13-deploy-with-docker-compose) |

---

## 1. Database (PostgreSQL + pgvector)

### What it does
Stores incidents, workflows, users, document chunks, embeddings, retrieval audit logs.

### Setup

**Option A — Docker Compose (included)**

```bash
docker compose up -d postgres redis
```

Migrations run automatically on API startup (`alembic upgrade head`).

**Option B — Managed Postgres (RDS, Cloud SQL, Azure Database)**

1. Create PostgreSQL 17 instance.
2. Enable the `vector` extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Set `DATABASE_URL`:
   ```
   postgresql+asyncpg://USER:PASSWORD@HOST:5432/incident
   ```
4. Run migrations from your machine or CI:
   ```bash
   alembic upgrade head
   ```

### Verify
```bash
curl http://localhost:8000/ready
# checks.postgres and checks.pgvector should be "ok"
```

---

## 2. Redis

### What it does
Celery broker, result backend, rate limiting.

### Setup
```bash
docker compose up -d redis
```

Set:
```
REDIS_URL=redis://HOST:6379/0
CELERY_BROKER_URL=redis://HOST:6379/0
CELERY_RESULT_BACKEND=redis://HOST:6379/1
```

---

## 3. OpenAI

### What it does
LLM reasoning (root cause, resolution, reports, log summarization) and embeddings (production RAG).

### Setup
1. Create an API key at https://platform.openai.com/api-keys
2. Set environment variables:
   ```
   OPENAI_API_KEY=sk-...
   LLM_MODEL=gpt-4o-mini          # or gpt-4o for higher quality
   EMBEDDING_MODEL=text-embedding-3-small
   EMBEDDING_DIMENSION=1536
   ```
3. Ensure billing and rate limits are sufficient for your incident volume.

### Verify
`/ready` returns `checks.openai: configured` in production.

**Note:** Development falls back to mock LLM/embeddings when no key is set. Production **requires** a real key.

---

## 4. Authentication & first admin

### What it does
JWT-based login. **No seeded users** — you create the first admin yourself.

### Setup

1. Generate a strong JWT secret (32+ characters):
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   ```
   JWT_SECRET=<output>
   JWT_EXPIRE_MINUTES=60
   ```

2. Start the API and register the **first user** (becomes admin automatically):
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/register \
     -H "Content-Type: application/json" \
     -d '{"email":"you@company.com","password":"YourSecurePass123!"}'
   ```

3. Login:
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/token \
     -H "Content-Type: application/json" \
     -d '{"email":"you@company.com","password":"YourSecurePass123!"}'
   ```

4. Create additional users (admin only):
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/users \
     -H "Authorization: Bearer <token>" \
     -H "Content-Type: application/json" \
     -d '{"email":"sre@company.com","password":"...","role":"sre"}'
   ```

### Bootstrap token (optional)
For controlled self-registration after the first admin:

```bash
# Generate once, store in secrets manager
BOOTSTRAP_TOKEN=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
```

Users register with:
```json
{"email":"...", "password":"...", "bootstrap_token":"<token>", "role":"sre"}
```

### Dev-only seed (not for production)
```bash
python scripts/seed.py --email admin@dev.local --password devpass123
```

---

## 5. Cloud Logging

The log agent queries **Google Cloud Logging** or **Grafana Loki**. At least one is required in production.

### Option A — Google Cloud Logging (recommended on GCP/GKE)

1. **Create a service account** in GCP Console → IAM → Service Accounts.
2. Grant role: `roles/logging.viewer` (Logs Viewer).
3. Download JSON key and mount it into the container:
   ```
   GOOGLE_APPLICATION_CREDENTIALS=/secrets/gcp-logging-sa.json
   GCP_PROJECT_ID=your-gcp-project
   GCP_LOG_FILTER=resource.type="k8s_container" AND severity>=ERROR
   ```
4. Mount the secret in Docker/K8s:
   ```yaml
   volumes:
     - name: gcp-sa
       secret:
         secretName: gcp-logging-sa
   volumeMounts:
     - name: gcp-sa
       mountPath: /secrets
       readOnly: true
   ```

**Useful filters:**
```
resource.type="k8s_container" AND resource.labels.namespace_name="production"
resource.type="cloud_run_revision" AND severity>=ERROR
```

### Option B — Grafana Loki

```
LOKI_URL=https://loki.your-company.com
LOKI_QUERY={namespace="production", app="api"} |= "error"
```

Ensure the API/worker can reach Loki over the network.

### Verify
Trigger an investigation on an incident. The log agent output should show real log clusters, not `"No logs configured"`.

---

## 6. GitHub (deployments + git)

### What it does
- **Deployment agent**: GitHub Deployments API + Actions workflow runs
- **Git agent**: recent commits and PRs

### Setup
1. Create a GitHub Personal Access Token (classic) or fine-grained token with:
   - `repo` (read)
   - `actions:read`
   - `deployments:read`
2. Set:
   ```
   GITHUB_TOKEN=ghp_...
   GITHUB_REPO=your-org/your-service-repo
   ```

### Verify
Deployment agent evidence should include real SHAs, environments, and workflow run names.

---

## 7. Prometheus

### What it does
Metrics agent queries error rate, latency, saturation.

### Setup
```
PROMETHEUS_URL=https://prometheus.your-company.com
```

Ensure Prometheus scrapes your services with labels matching incident `service_tags` (e.g. `service="api"`).

---

## 8. Kubernetes

### What it does
Kubernetes agent inspects pods, events, and resource issues.

### Setup

**In-cluster (recommended):**
- Deploy API/worker with a ServiceAccount that has `get/list/watch` on pods, events, deployments in target namespaces.

**Out-of-cluster:**
```
KUBECONFIG=/path/to/kubeconfig
```

Mount kubeconfig into the container if using Docker Compose.

---

## 9. Slack

### What it does
Notification agent posts investigation reports to a channel.

### Setup
1. Create a Slack app → OAuth & Permissions → `chat:write`
2. Install to workspace, copy Bot User OAuth Token:
   ```
   SLACK_BOT_TOKEN=xoxb-...
   SLACK_CHANNEL=#incidents
   ```
3. Invite the bot to the channel.

In production with `STRICT_INTEGRATIONS=true`, missing Slack config returns an error instead of a fake success.

---

## 10. Jira

### What it does
Creates incident tickets from investigation results.

### Setup
1. Create API token: https://id.atlassian.com/manage-profile/security/api-tokens
2. Set:
   ```
   JIRA_URL=https://your-company.atlassian.net
   JIRA_API_TOKEN=...
   JIRA_USER_EMAIL=incident-bot@company.com
   JIRA_PROJECT_KEY=INC
   ```
3. Ensure an **Incident** issue type exists in the project.

---

## 11. Runbook documentation (RAG)

### What it does
Hybrid retrieval (pgvector + PostgreSQL full-text search) over runbooks and postmortems.

### Setup
1. Mount docs into the container:
   ```
   DOCS_PATH=/data/docs
   ```
   Docker Compose already mounts `./data/docs:/data/docs`.

2. Add markdown/PDF runbooks organized by service:
   ```
   data/docs/
     api/
       runbook.md
       postmortem-2024-01.md
     payments/
       runbook.md
   ```

3. Ingest via API:
   ```bash
   curl -X POST http://localhost:8000/api/v1/documents/ingest \
     -H "Authorization: Bearer <token>" \
     -H "Content-Type: application/json" \
     -d '{"title":"API Runbook","source_path":"api/runbook.md","service_name":"api"}'
   ```

Retrieval is audited in `retrieval_logs` and `retrieved_chunks` tables.

---

## 12. Production environment variables

Copy `.env.example` to `.env` and set:

```bash
ENVIRONMENT=production
STRICT_INTEGRATIONS=true

DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://...
OPENAI_API_KEY=sk-...
JWT_SECRET=<48-char-random>

GCP_PROJECT_ID=...
GOOGLE_APPLICATION_CREDENTIALS=/secrets/gcp-logging-sa.json

GITHUB_TOKEN=...
GITHUB_REPO=org/repo

PROMETHEUS_URL=...
SLACK_BOT_TOKEN=...
JIRA_URL=...
JIRA_API_TOKEN=...
JIRA_USER_EMAIL=...

CORS_ORIGINS=["https://incidents.your-company.com"]
```

---

## 13. Deploy with Docker Compose

```bash
# 1. Configure secrets
cp .env.example .env
# Edit .env — set ENVIRONMENT=production and all required values

# 2. Add GCP service account (if using Cloud Logging)
mkdir -p secrets
cp ~/Downloads/gcp-logging-sa.json secrets/
# Update GOOGLE_APPLICATION_CREDENTIALS in .env

# 3. Add runbooks
mkdir -p data/docs/api
# copy your markdown files

# 4. Start stack
docker compose up -d --build

# 5. Wait for healthy
curl http://localhost:8000/ready

# 6. Register first admin
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@company.com","password":"..."}'

# 7. Create an incident and investigate
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@company.com","password":"..."}' | jq -r .access_token)

curl -X POST http://localhost:8000/api/v1/incidents \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"API error rate spike","severity":"high","service_tags":["api"]}'
```

---

## 14. Kubernetes deployment (outline)

For production beyond Docker Compose:

| Component | Recommendation |
|-----------|----------------|
| API | Deployment + HPA, 2+ replicas |
| Worker | Deployment, separate from API |
| Postgres | Managed (RDS/Cloud SQL) |
| Redis | Managed (ElastiCache/Memorystore) |
| Secrets | K8s Secrets or external secrets operator |
| Ingress | TLS termination, restrict CORS at ingress + app |
| Probes | `livenessProbe: /health`, `readinessProbe: /ready` |
| GCP SA | Workload Identity or mounted secret |

Example probes:
```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
readinessProbe:
  httpGet:
    path: /ready
    port: 8000
  initialDelaySeconds: 15
```

---

## 15. Human-in-the-loop feedback

After investigation completes, SREs can submit feedback:

```bash
curl -X POST http://localhost:8000/api/v1/incidents/{id}/feedback \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Root cause confirmed","rating":5,"accept_report":true}'
```

`accept_report: true` marks the incident as resolved.

---

## 16. Troubleshooting

| Symptom | Fix |
|---------|-----|
| `/ready` 503, postgres error | Check `DATABASE_URL`, ensure Postgres is running |
| `/ready` 503, pgvector error | Run `CREATE EXTENSION vector;` |
| App won't start in production | Check logs for `Production configuration invalid` — fix JWT, OpenAI, GCP/Loki, GitHub |
| Log agent empty | Verify GCP SA permissions or Loki URL; check `GCP_LOG_FILTER` |
| Deployment agent empty | Verify `GITHUB_TOKEN` scopes and `GITHUB_REPO` format `org/repo` |
| Mock LLM in workers | Set `OPENAI_API_KEY` in worker environment (same as API) |
| Registration 403 | First user only without token; use bootstrap token or admin creates user |
| RAG returns nothing | Ingest docs; run migration 002 (`alembic upgrade head`) |

---

## 17. Security hardening summary

- No default admin user — register explicitly
- JWT secret ≥ 32 chars, not a default value
- CORS restricted to your frontend origin(s)
- Rate limits on login (10/min) and registration (5/min)
- Audit log entries for user creation, incident creation, investigations, feedback
- Retrieval audit trail for RAG queries
- `STRICT_INTEGRATIONS=true` fails Slack/Jira when not configured (no silent stubs)

---

## Related docs

- [DEPLOYMENT.md](./DEPLOYMENT.md) — application deployment overview
- [API-SPEC.md](./API-SPEC.md) — full API reference
- [ADR-004](./adr/ADR-004-hybrid-rag.md) — hybrid RAG design
