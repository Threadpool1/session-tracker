from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class ProjectBase(BaseModel):
    project_name: Optional[str] = None
    project_path: str
    workspace_type: str
    project_type: Optional[str] = None
    primary_language: Optional[str] = None
    build_tool: Optional[str] = None
    framework: Optional[str] = None
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = None
    project_type: Optional[str] = None
    primary_language: Optional[str] = None
    build_tool: Optional[str] = None
    framework: Optional[str] = None
    description: Optional[str] = None


class ProjectRead(ProjectBase):
    id: int
    git_remote: Optional[str] = None
    default_branch: Optional[str] = None
    module_count: Optional[int] = None
    modules_summary: Optional[Any] = None
    total_files: Optional[int] = None
    code_files: Optional[int] = None
    has_frontend: Optional[int] = None
    has_backend: Optional[int] = None
    tech_stack: list[str] = []
    last_session_at: Optional[datetime] = None
    total_sessions: int = 0
    init_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ProjectDetail(ProjectRead):
    stats: Optional[dict] = None
    updated_at: Optional[datetime] = None
