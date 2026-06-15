from sqlalchemy.orm import Session
from app.models.project import Project


def get_project(db: Session, project_id: int):
    return db.query(Project).filter(Project.id == project_id).first()


def list_projects(db: Session, keyword: str = None, page: int = 1, size: int = 20):
    q = db.query(Project)
    if keyword:
        q = q.filter(Project.project_name.contains(keyword))
    total = q.count()
    items = q.order_by(Project.last_session_at.desc()).offset((page - 1) * size).limit(size).all()
    return total, items


def create_project(db: Session, data: dict):
    p = Project(**data)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def update_project(db: Session, project_id: int, data: dict):
    p = get_project(db, project_id)
    if not p:
        return None
    for k, v in data.items():
        if v is not None:
            setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


def delete_project(db: Session, project_id: int):
    p = get_project(db, project_id)
    if not p:
        return False
    db.delete(p)
    db.commit()
    return True


def build_tech_stack(p: Project) -> list[str]:
    stack = []
    if p.primary_language:
        stack.append(p.primary_language)
    if p.framework:
        stack.append(p.framework)
    if p.has_frontend:
        stack.append("Frontend")
    if p.has_backend:
        stack.append("Backend")
    return stack
