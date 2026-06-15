from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.dependencies import get_db
from app.models.session_skill import SessionSkill
from app.models.session import Session as SessionModel

router = APIRouter(prefix="/skills", tags=["Skills"])


@router.get("")
def list_skills(
    page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
    keyword: str = Query(None), date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    q = db.query(
        SessionSkill.skill_name,
        func.max(SessionSkill.skill_description).label("skill_description"),
        func.sum(SessionSkill.call_count).label("total_calls"),
        func.max(SessionSkill.last_call_at).label("last_used_at"),
    )
    if project_id:
        q = q.join(SessionModel, SessionSkill.session_id == SessionModel.id).filter(SessionModel.project_id == project_id)
    if date_from:
        q = q.filter(SessionSkill.last_call_at >= date_from)
    if date_to:
        q = q.filter(SessionSkill.last_call_at <= date_to)
    if keyword:
        q = q.filter(SessionSkill.skill_name.contains(keyword))
    q = q.group_by(SessionSkill.skill_name)
    total = q.count()
    rows = q.order_by(func.sum(SessionSkill.call_count).desc()).offset((page - 1) * size).limit(size).all()
    items = [{"skill_name": r[0], "skill_description": r[1], "total_calls": int(r[2] or 0), "last_used_at": r[3]} for r in rows]
    return {"total": total, "page": page, "size": size, "items": items}


@router.get("/{name}")
def get_skill_detail(name: str, db: Session = Depends(get_db)):
    row = db.query(
        func.min(SessionSkill.first_call_at),
        func.max(SessionSkill.last_call_at),
        func.sum(SessionSkill.call_count),
        func.count(func.distinct(SessionSkill.session_id)),
    ).filter(SessionSkill.skill_name == name).first()
    if not row or row[2] is None:
        from fastapi import HTTPException
        raise HTTPException(404, "Skill 不存在")
    return {
        "skill_name": name,
        "total_calls": int(row[2] or 0),
        "first_used_at": row[0],
        "last_used_at": row[1],
        "sessions_used": row[3] or 0,
    }


@router.get("/{name}/stats")
def get_skill_stats(name: str, db: Session = Depends(get_db)):
    rows = db.query(
        func.date(SessionModel.start_time),
        func.sum(SessionSkill.call_count),
        func.avg(SessionModel.turn_count),
    ).join(SessionModel, SessionSkill.session_id == SessionModel.id).filter(
        SessionSkill.skill_name == name,
    ).group_by(func.date(SessionModel.start_time)).order_by(func.date(SessionModel.start_time)).all()

    daily = [{"date": str(r[0]), "calls": int(r[1] or 0), "avg_turns": round(float(r[2] or 0), 1)} for r in rows]
    peak = max(daily, key=lambda d: d["calls"]) if daily else None
    avg = sum(d["calls"] for d in daily) / len(daily) if daily else 0
    return {"skill_name": name, "daily": daily, "peak": peak, "daily_avg": round(avg, 1)}
