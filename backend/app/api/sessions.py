from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.services import session_service
from app.schemas.session import SessionRead, SessionDetail

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.get("")
def list_sessions(
    page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
    type: str = Query(None), model: str = Query(None),
    date_from: str = Query(None), date_to: str = Query(None),
    keyword: str = Query(None), project_id: int = Query(None),
    tags: str = Query(None), db: Session = Depends(get_db),
):
    total, items = session_service.list_sessions(
        db, page, size, type, model, date_from, date_to, keyword, project_id, tags,
    )
    return {"total": total, "page": page, "size": size, "items": [SessionRead.model_validate(s) for s in items]}


@router.get("/{session_id}", response_model=SessionDetail)
def get_session(session_id: int, db: Session = Depends(get_db)):
    s = session_service.get_session(db, session_id)
    if not s:
        raise HTTPException(404, "会话不存在")
    return SessionDetail.model_validate(s)
