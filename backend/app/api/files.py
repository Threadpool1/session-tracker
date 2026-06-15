from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from openpyxl import Workbook
from io import BytesIO
from app.core.dependencies import get_db
from app.models.session import Session as SessionModel

router = APIRouter(prefix="/files", tags=["Files"])


@router.get("/summary")
def list_file_changes(
    page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
    keyword: str = Query(None), date_from: str = Query(None), date_to: str = Query(None),
    file_type: str = Query(None), db: Session = Depends(get_db),
):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if keyword:
        q = q.filter(SessionModel.title.contains(keyword))
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if file_type:
        q = q.filter(func.json_contains_path(SessionModel.file_changes_detail, "one", f"$.{file_type}"))

    total = q.count()
    rows = q.order_by(SessionModel.start_time.desc()).offset((page - 1) * size).limit(size).all()

    items = []
    for s in rows:
        ftypes = []
        if s.file_changes_detail:
            ftypes = [{"type": k, "count": v} for k, v in (s.file_changes_detail or {}).items()]
        items.append({
            "session_id": s.id, "session_title": s.title, "start_time": s.start_time,
            "files_created": s.files_created or 0, "files_modified": s.files_modified or 0,
            "files_deleted": s.files_deleted or 0, "file_types": ftypes,
        })
    return {"total": total, "page": page, "size": size, "items": items}


@router.get("/export")
def export_file_changes(
    date_from: str = Query(None), date_to: str = Query(None),
    file_type: str = Query(None), db: Session = Depends(get_db),
):
    q = db.query(SessionModel).filter(SessionModel.status == "complete")
    if date_from:
        q = q.filter(func.date(SessionModel.start_time) >= date_from)
    if date_to:
        q = q.filter(func.date(SessionModel.start_time) <= date_to)
    if file_type:
        q = q.filter(func.json_contains_path(SessionModel.file_changes_detail, "one", f"$.{file_type}"))
    rows = q.order_by(SessionModel.start_time.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "文件变更"
    ws.append(["会话标题", "时间", "新建", "修改", "删除", "文件类型"])
    for s in rows:
        types_str = ", ".join(f"{k}:{v}" for k, v in (s.file_changes_detail or {}).items())
        ws.append([s.title or "", str(s.start_time or ""), s.files_created or 0,
                    s.files_modified or 0, s.files_deleted or 0, types_str])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=file_changes.xlsx"})
