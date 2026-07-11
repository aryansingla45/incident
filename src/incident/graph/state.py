import operator
from typing import Annotated, Any, TypedDict


class InvestigationState(TypedDict, total=False):
    incident_id: str
    workflow_id: str
    alert: dict[str, Any]
    context: dict[str, Any]
    agent_outputs: Annotated[dict[str, dict], operator.or_]
    root_causes: list[dict]
    resolutions: list[dict]
    report: str
    errors: list[str]
    current_step: str
    collectors_to_run: list[str]
    awaiting_feedback: bool
