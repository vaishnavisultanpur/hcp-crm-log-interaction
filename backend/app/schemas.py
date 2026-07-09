import datetime as dt
from typing import Optional, List, Any

from pydantic import BaseModel, ConfigDict


class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    tier: Optional[str] = "B"


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: dt.datetime


class InteractionBase(BaseModel):
    hcp_id: int
    rep_name: Optional[str] = "Field Rep"
    interaction_type: Optional[str] = "Visit"
    interaction_date: Optional[dt.datetime] = None
    topics_discussed: Optional[str] = None
    products_discussed: Optional[List[str]] = []
    samples_provided: Optional[List[dict]] = []
    notes: Optional[str] = None
    sentiment: Optional[str] = None
    follow_up_date: Optional[dt.datetime] = None
    follow_up_notes: Optional[str] = None
    source: Optional[str] = "form"


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    interaction_type: Optional[str] = None
    interaction_date: Optional[dt.datetime] = None
    topics_discussed: Optional[str] = None
    products_discussed: Optional[List[str]] = None
    samples_provided: Optional[List[dict]] = None
    notes: Optional[str] = None
    sentiment: Optional[str] = None
    follow_up_date: Optional[dt.datetime] = None
    follow_up_notes: Optional[str] = None


class InteractionOut(InteractionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ai_summary: Optional[str] = None
    created_at: dt.datetime
    updated_at: dt.datetime


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: List[Any] = []
