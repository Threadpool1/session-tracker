from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from openpyxl import Workbook
from io import BytesIO
from app.core.dependencies import get_db
from app.services import stats_service

router = APIRouter(prefix="/stats", tags=["Stats"])


@router.get("/daily")
def daily_stats(date: str = Query(...), db: Session = Depends(get_db)):
    from datetime import date as dt
    return stats_service.get_daily_stats(db, dt.fromisoformat(date))


@router.get("/daily-summary")
def daily_summary(
    page: int = Query(1, ge=1), size: int = Query(30, ge=1, le=100),
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    total, items, summary = stats_service.get_daily_summary(db, date_from, date_to, project_id, page, size)
    return {"total": total, "page": page, "size": size, "summary": summary, "items": items}


@router.get("/daily/export")
def daily_export(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    total, items, _ = stats_service.get_daily_summary(db, date_from, date_to, project_id, 1, 10000)
    wb = Workbook()
    ws = wb.active
    ws.title = "每日汇总"
    ws.append(["日期", "会话数", "Token消耗", "耗时(秒)", "费用USD", "缓存命中率"])
    for r in items:
        ws.append([r["date"], r["session_count"], r["total_tokens"],
                    r["total_duration_seconds"], r["total_cost_usd"], r["cache_hit_rate"]])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=daily_summary.xlsx"})


@router.get("/trend")
def trend(
    period: str = Query("30d"), metric: str = Query("tokens"),
    group_by: str = Query(None), project_id: int = Query(None),
    db: Session = Depends(get_db),
):
    return stats_service.get_trend(db, period, metric, group_by, project_id)


@router.get("/by-type")
def by_type(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    return {"items": stats_service.get_by_type(db, date_from, date_to, project_id)}


@router.get("/by-tool")
def by_tool(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    return {"items": stats_service.get_by_tool(db, date_from, date_to, project_id)}


@router.get("/cache-comparison")
def cache_comparison(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    return stats_service.get_cache_comparison(db, date_from, date_to, project_id)


@router.get("/insights")
def insights(project_id: int = Query(None), db: Session = Depends(get_db)):
    return {"insights": stats_service.get_insights(db, project_id)}


@router.get("/efficiency/export")
def efficiency_export(
    date_from: str = Query(None), date_to: str = Query(None),
    project_id: int = Query(None), db: Session = Depends(get_db),
):
    bt = stats_service.get_by_type(db, date_from, date_to, project_id)
    wb = Workbook()
    ws = wb.active
    ws.title = "效率报告"
    ws.append(["会话类型", "会话数", "总调用次数", "平均Token", "平均耗时(秒)", "成功率", "费用USD"])
    for r in bt:
        ws.append([r["session_type"], r["total_sessions"], r["total_calls"],
                    r["avg_tokens"], r["avg_duration_seconds"], r["success_rate"], r["total_cost_usd"]])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=efficiency_report.xlsx"})
