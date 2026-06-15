from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.services import stats_service

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/stats")
def get_model_stats(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    items = stats_service.get_model_stats(db, date_from, date_to, project_id)
    return {"items": items}


@router.get("/stats/export")
def export_model_stats(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    from fastapi.responses import StreamingResponse
    from openpyxl import Workbook
    from io import BytesIO

    items = stats_service.get_model_stats(db, date_from, date_to, project_id)
    wb = Workbook()
    ws = wb.active
    ws.title = "模型使用统计"
    ws.append(["模型", "会话数", "总调用次数", "总输入Token", "总输出Token", "平均轮次", "平均费用USD"])
    for it in items:
        ws.append([it["model_name"], it["total_sessions"], it["total_calls"],
                    it["total_input_tokens"], it["total_output_tokens"],
                    it["avg_turns"], it["avg_cost_usd"]])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=model_stats.xlsx"})
