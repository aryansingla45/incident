from fastapi import Response
from fastapi import APIRouter

from incident.infrastructure.observability.metrics import get_metrics

router = APIRouter(tags=["metrics"])


@router.get("/metrics")
async def metrics() -> Response:
    return Response(content=get_metrics(), media_type="text/plain")
