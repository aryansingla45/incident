# Incident Response Platform

Autonomous AI Incident Response platform that assists SREs during production incidents.

## Quick Start

```bash
cp .env.example .env
docker compose up --build
curl http://localhost:8000/health
```

## Development

```bash
pip install -e ".[dev]"
make test
make migrate
make seed
```

Default admin (after seed): `admin@incident.local` / `admin123`

## Documentation

Full technical documentation is in [`docs/`](docs/README.md):

| Document | Description |
|----------|-------------|
| [ARD](docs/ARD.md) | Architecture Requirements |
| [TRD](docs/TRD.md) | Technical Requirements |
| [DDD](docs/DDD.md) | Domain-Driven Design |
| [DDDD](docs/DDDD.md) | Detailed Design |
| [API-SPEC](docs/API-SPEC.md) | REST API Specification |
| [DEPLOYMENT](docs/DEPLOYMENT.md) | Deployment Guide |
| [ADR](docs/adr/README.md) | Architecture Decision Records |

## Architecture

- **FastAPI** REST API with SSE streaming
- **LangGraph** multi-agent investigation orchestration
- **PostgreSQL 17 + pgvector** for data and RAG
- **Celery + Redis** for background jobs
- **Clean Architecture** with provider abstractions

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Liveness probe |
| `/ready` | GET | Readiness probe |
| `/metrics` | GET | Prometheus metrics |
| `/api/v1/auth/token` | POST | JWT login |
| `/api/v1/incidents` | POST/GET | Create/list incidents |
| `/api/v1/incidents/{id}` | GET | Incident details |
| `/api/v1/incidents/{id}/investigate` | POST | Trigger investigation |
| `/api/v1/incidents/{id}/timeline` | GET | Event timeline |
| `/api/v1/incidents/{id}/agents` | GET | Agent outputs |
| `/api/v1/incidents/{id}/report` | GET | Generated report |
| `/api/v1/incidents/{id}/stream` | GET | SSE progress |
| `/api/v1/documents/upload` | POST | Upload documentation |
| `/api/v1/documents/search` | GET | Search documentation |
| `/api/v1/providers` | GET/POST | Configure providers |

## Investigation Flow

```
Alert → Incident → LangGraph Agents → Root Cause → Resolution → Report → Slack/Jira
```

Agents: Metrics, Logs, Kubernetes, Deployment, Git, Documentation, Similar Incidents, Root Cause, Resolution, Report, Notification.

## Testing

```bash
# Unit tests (no Docker required)
python -m pytest tests/unit -v

# Integration tests (requires PostgreSQL)
docker compose up postgres -d
python -m pytest tests/ -v
```

Set `CELERY_EAGER=true` for synchronous investigation in tests.
