from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class ToolDetail(BaseModel):
    name: str
    count: int
    files: list[str] = []


class TurnRead(BaseModel):
    id: int
    turn_index: int
    model: Optional[str] = None
    role: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_ms: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    cache_read_tokens: Optional[int] = None
    cache_creation_tokens: Optional[int] = None
    cache_hit: Optional[bool] = None
    cache_hit_pct: Optional[float] = None
    thinking_enabled: Optional[bool] = None
    tool_calls_count: Optional[int] = None
    tool_write: Optional[int] = None
    tool_edit: Optional[int] = None
    tool_bash: Optional[int] = None
    tool_read: Optional[int] = None
    tools: list[ToolDetail] = []
    user_prompt: Optional[str] = None

    class Config:
        from_attributes = True
