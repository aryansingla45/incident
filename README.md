# Incident Response Platform

Autonomous AI Incident Response platform that assists SREs during production incidents.

## Quick Start

```bash
# Copy environment file
cp .env.example .env

# Start all services
docker compose up --build

# Health check
curl http://localhost:8000/health
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Architecture

- **FastAPI** REST API with SSE streaming
- **LangGraph** multi-agent investigation orchestration
- **PostgreSQL 17 + pgvector** for data and RAG
- **Celery + Redis** for background jobs
- **Clean Architecture** with provider abstractions

## API

- `GET /health` - Liveness probe
- `GET /ready` - Readiness probe
- `POST /api/v1/incidents` - Create incident
- `POST /api/v1/incidents/{id}/investigate` - Trigger investigation

See `.env.example` for configuration options.
