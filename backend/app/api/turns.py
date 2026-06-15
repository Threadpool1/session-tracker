import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.services import session_service
from app.schemas.turn import TurnRead, ToolDetail

router = APIRouter(prefix="/sessions", tags=["Turns"])


def _build_turn_response(t) -> TurnRead:
    d = TurnRead.model_validate(t)
    # 从 turn_metadata JSON 提取 tools 明细和 user_prompt
    meta = t.turn_metadata
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except (json.JSONDecodeError, TypeError):
            meta = {}
    if meta:
        if "tools" in meta:
            d.tools = [ToolDetail(**td) for td in meta["tools"]]
        if "user_prompt" in meta:
            d.user_prompt = meta["user_prompt"]
    # cache_hit_pct
    if t.input_tokens and t.input_tokens > 0:
        d.cache_hit_pct = round((t.cache_read_tokens or 0) / t.input_tokens * 100, 1)
    else:
        d.cache_hit_pct = 0.0
    return d


@router.get("/{session_id}/turns")
def list_turns(session_id: int, db: Session = Depends(get_db)):
    s = session_service.get_session(db, session_id)
    if not s:
        raise HTTPException(404, "会话不存在")
    turns = session_service.get_session_turns(db, s.id)
    return {"items": [_build_turn_response(t) for t in turns]}


@router.get("/{session_id}/skills")
def list_session_skills(session_id: int, db: Session = Depends(get_db)):
    s = session_service.get_session(db, session_id)
    if not s:
        raise HTTPException(404, "会话不存在")
    skills = session_service.get_session_skills(db, s.id)
    return {"items": [
        {"skill_name": sk.skill_name, "skill_description": sk.skill_description,
         "call_count": sk.call_count, "first_call_at": sk.first_call_at, "last_call_at": sk.last_call_at}
        for sk in skills
    ]}


@router.get("/{session_id}/events")
def list_session_events(session_id: int, db: Session = Depends(get_db)):
    s = session_service.get_session(db, session_id)
    if not s:
        raise HTTPException(404, "会话不存在")
    events = session_service.get_session_events(db, s.id)
    return {"items": [
        {"id": e.id, "event_type": e.event_type, "event_time": e.event_time,
         "turn_index": e.turn_index, "event_detail": e.event_detail}
        for e in events
    ]}


@router.get("/{session_id}/file-changes")
def list_session_file_changes(session_id: int, db: Session = Depends(get_db)):
    s = session_service.get_session(db, session_id)
    if not s:
        raise HTTPException(404, "会话不存在")
    return session_service.get_session_file_changes(db, s.id)
