from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.dependencies import get_db
from app.services import project_service
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectRead, ProjectDetail
from app.models.session import Session as SessionModel

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("")
def list_projects(
    page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
    keyword: str = Query(None), db: Session = Depends(get_db),
):
    total, items = project_service.list_projects(db, keyword, page, size)
    result = []
    for p in items:
        d = ProjectRead.model_validate(p)
        d.tech_stack = project_service.build_tech_stack(p)
        d.total_sessions = db.query(SessionModel).filter(SessionModel.project_id == p.id).count()
        result.append(d)
    return {"total": total, "page": page, "size": size, "items": result}


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: Session = Depends(get_db)):
    p = project_service.get_project(db, project_id)
    if not p:
        raise HTTPException(404, "项目不存在")
    d = ProjectDetail.model_validate(p)
    d.tech_stack = project_service.build_tech_stack(p)
    d.total_sessions = db.query(SessionModel).filter(SessionModel.project_id == p.id).count()
    # stats
    s = db.query(SessionModel).filter(SessionModel.project_id == p.id, SessionModel.status == "complete")
    d.stats = {
        "total_sessions": s.count(),
        "total_tokens": s.with_entities(
            func.coalesce(func.sum(SessionModel.total_input_tokens + SessionModel.total_output_tokens), 0)
        ).scalar() or 0,
        "total_cost_usd": float(s.with_entities(
            func.coalesce(func.sum(SessionModel.estimated_cost_usd), 0)
        ).scalar() or 0),
        "avg_cache_hit_rate": 0,
    }
    return d


@router.post("", status_code=201, response_model=ProjectRead)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    p = project_service.create_project(db, data.model_dump())
    d = ProjectRead.model_validate(p)
    d.tech_stack = project_service.build_tech_stack(p)
    return d


@router.put("/{project_id}", response_model=ProjectRead)
def update_project(project_id: int, data: ProjectUpdate, db: Session = Depends(get_db)):
    p = project_service.update_project(db, project_id, data.model_dump(exclude_none=True))
    if not p:
        raise HTTPException(404, "项目不存在")
    d = ProjectRead.model_validate(p)
    d.tech_stack = project_service.build_tech_stack(p)
    return d


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    ok = project_service.delete_project(db, project_id)
    if not ok:
        raise HTTPException(404, "项目不存在")
    return None
