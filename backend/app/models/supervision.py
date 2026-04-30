"""Supervision Models Module"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime, timezone
from .base import BaseIDModel


class SupervisionRequestStatus:
    """Supervision request status constants."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class SupervisionSessionStatus:
    """Supervision session status constants."""
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class SupervisionCaseBrief(BaseModel):
    """Supervision case brief."""
    patient_code: str
    presenting_issue: str
    relevant_history: str
    interventions_tried: str
    supervision_goals: List[str] = Field(default_factory=list)


class SupervisionProfile(BaseIDModel):
    """Supervision profile model."""
    psychologist_id: str
    supervisor_id: str
    therapeutic_approach: str
    specialties: List[str] = Field(default_factory=list)
    experience_years: Optional[int] = None
    session_frequency: str = "monthly"
    rate_per_session: Optional[float] = None
    availability: Dict[str, List[str]] = Field(default_factory=dict)
    bio: Optional[str] = None
    active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SupervisionProfileUpsert(BaseModel):
    """Upsert supervision profile DTO."""
    therapeutic_approach: str
    specialties: List[str] = Field(default_factory=list)
    experience_years: Optional[int] = None
    session_frequency: str = "monthly"
    rate_per_session: Optional[float] = None
    availability: Dict[str, List[str]] = Field(default_factory=dict)
    bio: Optional[str] = None


class SupervisionRequest(BaseIDModel):
    """Supervision request model."""
    psychologist_id: str
    supervisor_id: str
    status: str = "pending"
    case_brief: Optional[SupervisionCaseBrief] = None
    preferred_dates: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    accepted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class SupervisionRequestCreate(BaseModel):
    """Create supervision request DTO."""
    supervisor_id: str
    case_brief: Optional[Dict] = None
    preferred_dates: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class SupervisionMessage(BaseIDModel):
    """Supervision message model."""
    request_id: str
    sender_id: str
    content: str
    attachments: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SupervisionMessageCreate(BaseModel):
    """Create supervision message DTO."""
    content: str
    attachments: List[str] = Field(default_factory=list)


class SupervisionSession(BaseIDModel):
    """Supervision session model."""
    request_id: str
    psychologist_id: str
    supervisor_id: str
    date: str
    hour: str
    duration_minutes: int = 50
    status: str = "scheduled"
    notes: Optional[str] = None
    recording_url: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SupervisionSlotUnlock(BaseModel):
    """Unlock supervision slot request."""
    supervisor_id: str
    date: str
    hour: str
    reason: Optional[str] = None
