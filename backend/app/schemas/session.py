from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class SessionRead(BaseModel):
    id: int
    session_id: str
    project_id: Optional[int] = None
    status: Optional[str] = None
    title: Optional[str] = None
    session_type: Optional[str] = None
    source: Optional[str] = None
    model: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    turn_count: Optional[int] = None
    total_input_tokens: Optional[int] = None
    total_output_tokens: Optional[int] = None
    estimated_cost_usd: Optional[float] = None
    tags: Optional[Any] = None

    class Config:
        from_attributes = True


class SessionDetail(SessionRead):
    permission_mode: Optional[str] = None
    user_message_count: Optional[int] = None
    cache_read_tokens: Optional[int] = None
    cache_creation_tokens: Optional[int] = None
    tool_calls_total: Optional[int] = None
    tool_calls_write: Optional[int] = None
    tool_calls_edit: Optional[int] = None
    tool_calls_bash: Optional[int] = None
    tool_calls_read: Optional[int] = None
    tool_calls_grep: Optional[int] = None
    tool_calls_glob: Optional[int] = None
    tool_calls_agent: Optional[int] = None
    tool_calls_other: Optional[int] = None
    compaction_count: Optional[int] = None
    interrupt_count: Optional[int] = None
    permission_deny_count: Optional[int] = None
    tool_error_count: Optional[int] = None
    files_created: Optional[int] = None
    files_modified: Optional[int] = None
    files_deleted: Optional[int] = None
    file_changes_detail: Optional[Any] = None
    transcript_path: Optional[str] = None
    created_at: Optional[datetime] = None
