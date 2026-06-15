from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class EventRead(BaseModel):
    id: int
    session_id: Optional[int] = None
    session_title: Optional[str] = None
    event_type: str
    event_time: Optional[datetime] = None
    turn_index: Optional[int] = None
    event_detail: Optional[str] = None

    class Config:
        from_attributes = True


class EventTypeItem(BaseModel):
    value: str
    label: str
    color: str
