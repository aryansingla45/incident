from prometheus_client import Counter, Histogram, generate_latest

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["method", "endpoint"])
INVESTIGATION_DURATION = Histogram("investigation_duration_seconds", "Investigation duration")
RAG_SEARCH_COUNT = Counter("rag_search_total", "RAG search requests")


def get_metrics() -> bytes:
    return generate_latest()
