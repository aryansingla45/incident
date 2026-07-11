import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class WorkflowStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentOutput(BaseModel):
    agent_name: str
    success: bool = True
    summary: str = ""
    evidence: list[dict] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    confidence: float | None = None
    error: str | None = None
    metadata: dict = Field(default_factory=dict)
    completed_at: datetime | None = None


class RootCause(BaseModel):
    description: str
    confidence: float
    evidence: list[str] = Field(default_factory=list)
    reasoning: str
    affected_services: list[str] = Field(default_factory=list)


class Resolution(BaseModel):
    action: str
    why: str
    expected_impact: str
    risks: str
    priority: int = 1


class InvestigationReport(BaseModel):
    executive_summary: str
    timeline: list[dict] = Field(default_factory=list)
    root_causes: list[RootCause] = Field(default_factory=list)
    evidence: list[dict] = Field(default_factory=list)
    recommended_actions: list[Resolution] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    lessons_learned: list[str] = Field(default_factory=list)
    markdown: str = ""
