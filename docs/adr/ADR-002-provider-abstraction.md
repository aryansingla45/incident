# ADR-002: Provider Abstraction with Stub Defaults

**Status:** Accepted  
**Date:** 2026-07-11

## Context

The platform integrates Prometheus, Kubernetes, GitHub, Slack, Jira, and filesystem documentation. Teams need local development and CI without live credentials. Business logic must not depend on vendor SDKs.

## Decision

Define abstract provider interfaces in `infrastructure/providers/base.py`. Implement:

- **Real providers** per integration (Prometheus, K8s, GitHub, Slack, Jira, filesystem)
- **Stub providers** returning empty structured results
- **ProviderRegistry** singleton with `register_*` methods
- **configure_providers()** called at FastAPI startup from environment variables

## Consequences

**Positive:**
- Agents work offline with stubs
- Easy to mock in tests
- New providers added without changing agent code

**Negative:**
- `provider_configs` database table not yet wired to runtime registry
- Logs and deployment providers remain stubs in v1

## References

- `src/incident/infrastructure/providers/`
- `src/incident/infrastructure/providers/setup.py`
