from pydantic import BaseModel
from typing import Optional


class DailyStats(BaseModel):
    date: str
    session_count: int = 0
    total_duration_seconds: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cache_tokens: int = 0
    total_cost_usd: float = 0.0
    cache_hit_rate: float = 0.0
    type_breakdown: dict[str, int] = {}


class DailySummaryRow(BaseModel):
    date: str
    session_count: int = 0
    total_tokens: int = 0
    total_duration_seconds: int = 0
    total_cost_usd: float = 0.0
    cache_hit_rate: float = 0.0
    model_distribution: dict[str, float] = {}
    type_distribution: dict[str, int] = {}


class TrendPoint(BaseModel):
    date: str
    input: Optional[int] = None
    output: Optional[int] = None
    cache: Optional[int] = None
    value: Optional[float] = None
    avg_ms: Optional[float] = None
    p95_ms: Optional[float] = None


class TrendData(BaseModel):
    period: str
    metric: str
    group_by: Optional[str] = None
    data: list | dict


class TypeBreakdown(BaseModel):
    session_type: str
    total_sessions: int = 0
    total_calls: int = 0
    avg_tokens: float = 0.0
    avg_duration_seconds: float = 0.0
    success_rate: float = 0.0
    total_cost_usd: float = 0.0


class ToolBreakdown(BaseModel):
    tool_name: str
    count: int = 0
    pct: float = 0.0


class CacheComparison(BaseModel):
    cached: dict
    uncached: dict


class Insight(BaseModel):
    type: str
    title: str
    detail: str
    change_pct: Optional[float] = None
    tokens_saved: Optional[int] = None
    cost_saved_usd: Optional[float] = None
    severity: str = "info"
