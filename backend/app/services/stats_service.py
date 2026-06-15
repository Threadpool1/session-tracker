"""
统计聚合 Service — 所有 stats/* 端点、models/stats、files/summary 的后端逻辑
"""
from sqlalchemy.orm import Session
from sqlalchemy import func, case, text
from datetime import date, timedelta
from app.models.session import Session as SessionModel
from app.models.turn import Turn
from app.models.session_skill import SessionSkill
from app.models.session_event import SessionEvent
from app.models.model_price import ModelPrice
from app.models.project import Project


# ---------------------------------------------------------------------------
# 每日概览 / 每日汇总
# ---------------------------------------------------------------------------

def get_daily_stats(db: Session, dt: date):
    rows = db.query(
        func.count(SessionModel.id),
        func.coalesce(func.sum(SessionModel.duration_seconds), 0),
        func.coalesce(func.sum(SessionModel.total_input_tokens), 0),
        func.coalesce(func.sum(SessionModel.total_output_tokens), 0),
        func.coalesce(func.sum(SessionModel.cache_read_tokens), 0),
    ).filter(
        func.date(SessionModel.start_time) == dt,
        SessionModel.status == "complete",
    ).first()

    cost = db.query(func.coalesce(func.sum(SessionModel.estimated_cost_usd), 0)).filter(
        func.date(SessionModel.start_time) == dt,
        SessionModel.status == "complete",
    ).scalar()

    type_rows = db.query(
        SessionModel.session_type,
        func.count(SessionModel.id),
    ).filter(
        func.date(SessionModel.start_time) == dt,
        SessionModel.status == "complete",
    ).group_by(SessionModel.session_type).all()

    total = rows[0] or 0
    input_t = rows[2] or 0
    cache_t = rows[4] or 0

    return {
        "date": dt.isoformat(),
        "session_count": total,
        "total_duration_seconds": int(rows[1] or 0),
        "total_input_tokens": int(input_t),
        "total_output_tokens": int(rows[3] or 0),
        "total_cache_tokens": int(cache_t),
        "total_cost_usd": float(cost or 0),
        "cache_hit_rate": round(cache_t / input_t, 4) if input_t > 0 else 0,
        "type_breakdown": {r[0]: r[1] for r in type_rows if r[0]},
    }


def get_daily_summary(db: Session, date_from: str = None, date_to: str = None,
                      project_id: int = None, page: int = 1, size: int = 30):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)

    # 按天分组
    sub = q.with_entities(
        func.date(SessionModel.start_time).label("dt"),
        func.count(SessionModel.id).label("cnt"),
        func.coalesce(func.sum(SessionModel.total_input_tokens + SessionModel.total_output_tokens), 0).label("tokens"),
        func.coalesce(func.sum(SessionModel.duration_seconds), 0).label("dur"),
        func.coalesce(func.sum(SessionModel.estimated_cost_usd), 0).label("cost"),
    ).group_by(func.date(SessionModel.start_time)).subquery()

    total_count = db.query(func.count()).select_from(sub).scalar()
    rows = db.query(sub).order_by(sub.c.dt.desc()).offset((page - 1) * size).limit(size).all()

    items = []
    for r in rows:
        items.append({
            "date": str(r.dt),
            "session_count": r.cnt,
            "total_tokens": int(r.tokens),
            "total_duration_seconds": int(r.dur),
            "total_cost_usd": float(r.cost),
            "cache_hit_rate": _day_cache_rate(db, r.dt, project_id),
            "model_distribution": {},
            "type_distribution": {},
        })

    # 汇总
    agg = db.query(
        func.coalesce(func.sum(SessionModel.total_input_tokens + SessionModel.total_output_tokens), 0),
        func.coalesce(func.sum(SessionModel.estimated_cost_usd), 0),
        func.count(SessionModel.id),
    ).filter(SessionModel.status == "complete")
    if date_from:
        agg = agg.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        agg = agg.filter(func.date(SessionModel.start_time) <= date_to)
    if project_id:
        agg = agg.filter(SessionModel.project_id == project_id)
    agg_row = agg.first()

    summary = {
        "total_tokens": int(agg_row[0]),
        "total_cost_usd": float(agg_row[1]),
        "total_sessions": agg_row[2],
        "avg_cache_hit_rate": _avg_cache_rate(db, date_from, date_to, project_id),
    }

    return total_count or 0, items, summary


def _day_cache_rate(db, dt, project_id=None):
    q = db.query(
        func.avg(case((SessionModel.total_input_tokens > 0,
                        SessionModel.cache_read_tokens / SessionModel.total_input_tokens), else_=0))
    ).filter(func.date(SessionModel.start_time) == dt, SessionModel.status == "complete")
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)
    r = q.scalar()
    return round(float(r or 0), 4)


def _avg_cache_rate(db, date_from, date_to, project_id):
    q = db.query(
        func.avg(case((SessionModel.total_input_tokens > 0,
                        SessionModel.cache_read_tokens / SessionModel.total_input_tokens), else_=0))
    ).filter(SessionModel.status == "complete")
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)
    r = q.scalar()
    return round(float(r or 0), 4)


# ---------------------------------------------------------------------------
# 趋势
# ---------------------------------------------------------------------------

def get_trend(db: Session, period: str = "30d", metric: str = "tokens",
              group_by: str = None, project_id: int = None):
    days = {"7d": 7, "30d": 30, "90d": 90}.get(period, 30)
    end = date.today()
    start = end - timedelta(days=days)

    q = db.query(SessionModel).filter(
        func.date(SessionModel.start_time) >= start,
        func.date(SessionModel.start_time) <= end,
        SessionModel.status == "complete",
    )
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)

    if group_by == "model":
        return _trend_grouped(db, q, start, end, metric, days, project_id)
    else:
        return _trend_simple(db, q, start, end, metric, days, project_id)


def _trend_simple(db, base_q, start, end, metric, days, project_id):
    data = []
    for i in range(days):
        dt = start + timedelta(days=i)
        q = base_q.filter(func.date(SessionModel.start_time) == dt)
        if metric == "tokens":
            row = q.with_entities(
                func.coalesce(func.sum(SessionModel.total_input_tokens), 0),
                func.coalesce(func.sum(SessionModel.total_output_tokens), 0),
                func.coalesce(func.sum(SessionModel.cache_read_tokens), 0),
            ).first()
            data.append({"date": dt.isoformat(), "input": int(row[0]), "output": int(row[1]), "cache": int(row[2])})
        elif metric == "avg_turns":
            val = q.with_entities(func.avg(SessionModel.turn_count)).scalar()
            data.append({"date": dt.isoformat(), "value": round(float(val or 0), 1)})
        elif metric == "sessions":
            cnt = q.count()
            data.append({"date": dt.isoformat(), "value": cnt})
        elif metric == "cache":
            val = q.with_entities(
                func.avg(case((SessionModel.total_input_tokens > 0,
                               SessionModel.cache_read_tokens * 100.0 / SessionModel.total_input_tokens), else_=0))
            ).scalar()
            data.append({"date": dt.isoformat(), "value": round(float(val or 0), 1)})
    return {"period": f"{days}d", "metric": metric, "data": data}


def _trend_grouped(db, base_q, start, end, metric, days, project_id):
    models = ["opus", "sonnet", "haiku"]
    result = {}
    for m in models:
        data = []
        for i in range(days):
            dt = start + timedelta(days=i)
            q = base_q.filter(func.date(SessionModel.start_time) == dt).filter(SessionModel.model.contains(m))
            row = q.with_entities(
                func.coalesce(func.sum(SessionModel.total_input_tokens), 0),
                func.coalesce(func.sum(SessionModel.total_output_tokens), 0),
                func.coalesce(func.sum(SessionModel.cache_read_tokens), 0),
            ).first()
            if row:
                data.append({"date": dt.isoformat(), "input": int(row[0]), "output": int(row[1]), "cache": int(row[2])})
        result[m] = data
    return {"period": f"{days}d", "metric": metric, "group_by": "model", "data": result}


# ---------------------------------------------------------------------------
# 按类型 / 按工具 / 缓存对比 / 洞察
# ---------------------------------------------------------------------------

def get_by_type(db: Session, date_from=None, date_to=None, project_id=None):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)

    rows = q.with_entities(
        SessionModel.session_type,
        func.count(SessionModel.id),
        func.coalesce(func.sum(SessionModel.turn_count), 0),
        func.coalesce(func.avg(SessionModel.total_input_tokens + SessionModel.total_output_tokens), 0),
        func.coalesce(func.avg(SessionModel.duration_seconds), 0),
        func.coalesce(func.sum(SessionModel.estimated_cost_usd), 0),
    ).group_by(SessionModel.session_type).all()

    items = []
    for r in rows:
        # success_rate: tool_error=0 AND interrupt=0 AND permission_deny=0
        success = db.query(func.count(SessionModel.id)).filter(
            SessionModel.session_type == r[0],
            SessionModel.status == "complete",
            SessionModel.tool_error_count == 0,
            SessionModel.interrupt_count == 0,
            SessionModel.permission_deny_count == 0,
        )
        if date_from: success = success.filter(func.date(SessionModel.start_time) >= date_from)
        if date_to: success = success.filter(func.date(SessionModel.start_time) <= date_to)
        if project_id: success = success.filter(SessionModel.project_id == project_id)
        sc = success.scalar() or 0
        total = r[1]

        items.append({
            "session_type": r[0],
            "total_sessions": total,
            "total_calls": int(r[2] or 0),
            "avg_tokens": round(float(r[3] or 0), 1),
            "avg_duration_seconds": round(float(r[4] or 0), 1),
            "success_rate": round(sc / total, 4) if total > 0 else 0,
            "total_cost_usd": round(float(r[5] or 0), 2),
        })
    return items


def get_by_tool(db: Session, date_from=None, date_to=None, project_id=None):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)

    rc = q.with_entities(
        func.coalesce(func.sum(SessionModel.tool_calls_write), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_bash), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_edit), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_read), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_grep), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_glob), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_agent), 0),
        func.coalesce(func.sum(SessionModel.tool_calls_other), 0),
    ).first()

    tools = [
        ("Write", int(rc[0] or 0)),
        ("Bash", int(rc[1] or 0)),
        ("Edit", int(rc[2] or 0)),
        ("Read", int(rc[3] or 0)),
    ]
    total = sum(c for _, c in tools)
    return [{"tool_name": n, "count": c, "pct": round(c / total, 4) if total > 0 else 0} for n, c in tools]


def get_cache_comparison(db: Session, date_from=None, date_to=None, project_id=None):
    def _stats(hit):
        q = db.query(SessionModel).filter(SessionModel.status == "complete")
        if hit:
            q = q.filter(SessionModel.cache_read_tokens > 0)
        else:
            q = q.filter(SessionModel.cache_read_tokens == 0)
        if date_from: q = q.filter(func.date(SessionModel.start_time) >= date_from)
        if date_to: q = q.filter(func.date(SessionModel.start_time) <= date_to)
        if project_id: q = q.filter(SessionModel.project_id == project_id)
        row = q.with_entities(
            func.avg(SessionModel.duration_seconds),
            func.avg(SessionModel.total_input_tokens + SessionModel.total_output_tokens),
            func.count(SessionModel.id),
        ).first()
        return {"avg_duration_ms": round(float(row[0] or 0) * 1000, 1),
                "avg_tokens": round(float(row[1] or 0), 1), "session_count": row[2]}

    cached = _stats(True)
    uncached = _stats(False)
    if cached["avg_duration_ms"] > 0 and uncached["avg_duration_ms"] > 0:
        improvement = round((uncached["avg_duration_ms"] - cached["avg_duration_ms"]) / uncached["avg_duration_ms"] * 100, 1)
    else:
        improvement = 0.0
    cached["improvement_pct"] = improvement
    return {"cached": cached, "uncached": uncached}


def get_insights(db: Session, project_id=None):
    insights = []
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)

    total_tokens = q.with_entities(
        func.coalesce(func.sum(SessionModel.cache_read_tokens), 0)
    ).scalar() or 0

    if total_tokens > 0:
        insights.append({
            "type": "cache_saving", "title": "缓存节省 Token",
            "detail": f"累计缓存命中 {total_tokens:,} token",
            "tokens_saved": int(total_tokens), "severity": "positive",
        })
    return insights


# ---------------------------------------------------------------------------
# 模型统计
# ---------------------------------------------------------------------------

def get_model_stats(db: Session, date_from=None, date_to=None, project_id=None):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)

    rows = q.with_entities(
        SessionModel.model,
        func.count(SessionModel.id),
        func.coalesce(func.sum(SessionModel.turn_count), 0),
        func.coalesce(func.sum(SessionModel.total_input_tokens), 0),
        func.coalesce(func.sum(SessionModel.total_output_tokens), 0),
        func.coalesce(func.avg(SessionModel.turn_count), 0),
        func.coalesce(func.avg(SessionModel.estimated_cost_usd), 0),
    ).group_by(SessionModel.model).all()

    items = []
    for r in rows:
        short = "opus" if "opus" in (r[0] or "") else ("sonnet" if "sonnet" in (r[0] or "") else "haiku" if "haiku" in (r[0] or "") else "")
        items.append({
            "model_name": r[0], "model_short": short,
            "total_sessions": r[1], "total_calls": int(r[2] or 0),
            "total_input_tokens": int(r[3] or 0), "total_output_tokens": int(r[4] or 0),
            "avg_turns": round(float(r[5] or 0), 1),
            "avg_cost_usd": round(float(r[6] or 0), 4),
            "avg_cache_hit_rate": 0,
        })
    return items
