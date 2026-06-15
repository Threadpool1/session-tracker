from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SkillRead(BaseModel):
    skill_name: str
    skill_description: Optional[str] = None
    total_calls: int = 0
    last_used_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SkillDetail(SkillRead):
    first_used_at: Optional[datetime] = None
    sessions_used: int = 0


class SkillTrendPoint(BaseModel):
    date: str
    calls: int
    avg_turns: float = 0


class SkillStats(BaseModel):
    skill_name: str
    daily: list[SkillTrendPoint] = []
    peak: Optional[dict] = None
    daily_avg: float = 0
