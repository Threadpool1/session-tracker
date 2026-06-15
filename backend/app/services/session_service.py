from sqlalchemy.orm import Session
from sqlalchemy import func, case
from app.models.session import Session as SessionModel
from app.models.turn import Turn
from app.models.session_skill import SessionSkill
from app.models.session_event import SessionEvent
from app.schemas.common import PaginationParams


def get_session(db: Session, session_id: int):
    return db.query(SessionModel).filter(SessionModel.id == session_id).first()


def list_sessions(
    db: Session,
    page: int = 1, size: int = 20,
    type_: str = None, model: str = None,
    date_from: str = None, date_to: str = None,
    keyword: str = None, project_id: int = None,
    tags: str = None,
):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if type_:
        q = q.filter(SessionModel.session_type == type_)
    if model:
        q = q.filter(SessionModel.model == model)
    if date_from:
        q = q.filter(SessionModel.start_time >= date_from)
    if date_to:
        q = q.filter(SessionModel.start_time <= date_to + " 23:59:59")
    if keyword:
        q = q.filter(SessionModel.title.contains(keyword))
    if project_id:
        q = q.filter(SessionModel.project_id == project_id)
    if tags:
        for t in tags.split(","):
            q = q.filter(func.json_contains(SessionModel.tags, f'"{t.strip()}"'))
    total = q.count()
    items = q.order_by(SessionModel.start_time.desc()).offset((page - 1) * size).limit(size).all()
    return total, items


def get_session_turns(db: Session, session_id: int):
    return db.query(Turn).filter(Turn.session_id == session_id).order_by(Turn.turn_index).all()


def get_session_skills(db: Session, session_id: int):
    return db.query(SessionSkill).filter(SessionSkill.session_id == session_id).all()


def get_session_events(db: Session, session_id: int):
    return db.query(SessionEvent).filter(SessionEvent.session_id == session_id).order_by(SessionEvent.event_time).all()


def get_session_file_changes(db: Session, session_id: int):
    s = get_session(db, session_id)
    if not s or not s.file_changes_detail:
        return {"files_created": s.files_created or 0, "files_modified": s.files_modified or 0,
                "files_deleted": s.files_deleted or 0, "file_types": []}
    file_types = [{"type": k, "count": v} for k, v in (s.file_changes_detail or {}).items()]
    return {
        "files_created": s.files_created or 0,
        "files_modified": s.files_modified or 0,
        "files_deleted": s.files_deleted or 0,
        "file_types": file_types,
    }
