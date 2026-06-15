from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.models.session_event import SessionEvent
from app.models.session import Session as SessionModel

router = APIRouter(prefix="/events", tags=["Events"])

EVENT_TYPES = [
    {"value": "compaction", "label": "上下文压缩", "color": "#8B5CF6"},
    {"value": "tool_error", "label": "工具执行失败", "color": "#EF4444"},
    {"value": "interruption", "label": "用户打断", "color": "#F59E0B"},
    {"value": "permission_deny", "label": "权限驳回", "color": "#EC4899"},
]


@router.get("")
def list_events(
    page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
    type: str = Query(None), date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), session_id: int = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(SessionEvent, SessionModel.title).join(SessionModel, SessionEvent.session_id == SessionModel.id)
    if type:
        q = q.filter(SessionEvent.event_type == type)
    if date_from:
        q = q.filter(SessionEvent.event_time >= date_from)
    if date_to:
        q = q.filter(SessionEvent.event_time <= date_to)
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)
    if session_id:
        q = q.filter(SessionEvent.session_id == session_id)
    total = q.count()
    rows = q.order_by(SessionEvent.event_time.desc()).offset((page - 1) * size).limit(size).all()
    items = [{
        "id": e.id, "session_id": e.session_id, "session_title": title,
        "event_type": e.event_type, "event_time": e.event_time,
        "turn_index": e.turn_index, "event_detail": e.event_detail,
    } for e, title in rows]
    return {"total": total, "page": page, "size": size, "items": items}


@router.get("/types")
def get_event_types():
    return {"types": EVENT_TYPES}
