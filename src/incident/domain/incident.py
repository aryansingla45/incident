import enum
import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class IncidentSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, enum.Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"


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


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    SRE = "sre"
    VIEWER = "viewer"


class CreateIncident(BaseModel):
    title: str
    description: str | None = None
    severity: IncidentSeverity = IncidentSeverity.MEDIUM
    alert_payload: dict = Field(default_factory=dict)
    service_tags: list[str] = Field(default_factory=list)


class IncidentSummary(BaseModel):
    id: uuid.UUID
    title: str
    severity: IncidentSeverity
    status: IncidentStatus
    service_tags: list[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
