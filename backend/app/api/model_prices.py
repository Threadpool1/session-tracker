from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.models.model_price import ModelPrice
from app.schemas.model_price import ModelPriceRead, ModelPriceCreate, ModelPriceUpdate, ModelPriceImportResult

router = APIRouter(prefix="/models/prices", tags=["Model Prices"])


@router.get("")
def list_prices(db: Session = Depends(get_db)):
    rows = db.query(ModelPrice).order_by(ModelPrice.model_name, ModelPrice.effective_from.desc()).all()
    return {"items": [ModelPriceRead.model_validate(r) for r in rows]}


@router.post("", status_code=201, response_model=ModelPriceRead)
def create_price(data: ModelPriceCreate, db: Session = Depends(get_db)):
    p = ModelPrice(**data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return ModelPriceRead.model_validate(p)


@router.put("/{price_id}", response_model=ModelPriceRead)
def update_price(price_id: int, data: ModelPriceUpdate, db: Session = Depends(get_db)):
    p = db.query(ModelPrice).filter(ModelPrice.id == price_id).first()
    if not p:
        raise HTTPException(404, "记录不存在")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return ModelPriceRead.model_validate(p)


@router.delete("/{price_id}", status_code=204)
def delete_price(price_id: int, db: Session = Depends(get_db)):
    p = db.query(ModelPrice).filter(ModelPrice.id == price_id).first()
    if not p:
        raise HTTPException(404, "记录不存在")
    db.delete(p)
    db.commit()
    return None


@router.post("/import", response_model=ModelPriceImportResult)
async def import_prices(file: UploadFile = File(...), db: Session = Depends(get_db)):
    from openpyxl import load_workbook
    from io import BytesIO

    contents = await file.read()
    wb = load_workbook(filename=BytesIO(contents))
    ws = wb.active
    result = {"imported": 0, "skipped": 0, "errors": []}

    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not row or not row[0]:
            continue
        try:
            model_name, input_p, output_p, cache_p, eff_from = row[0], float(row[1]), float(row[2]), float(row[3]) if row[3] else None, str(row[4])
            p = ModelPrice(model_name=model_name, input_price_per_1m=input_p,
                           output_price_per_1m=output_p, cache_read_price_per_1m=cache_p,
                           effective_from=eff_from)
            db.add(p)
            result["imported"] += 1
        except Exception as e:
            result["errors"].append(f"Row {i}: {str(e)}")

    db.commit()
    return result


@router.get("/export")
def export_prices(db: Session = Depends(get_db)):
    from fastapi.responses import StreamingResponse
    from openpyxl import Workbook
    from io import BytesIO

    rows = db.query(ModelPrice).order_by(ModelPrice.model_name, ModelPrice.effective_from.desc()).all()
    wb = Workbook()
    ws = wb.active
    ws.title = "模型单价"
    ws.append(["model_name", "input_price_per_1m", "output_price_per_1m", "cache_read_price_per_1m", "effective_from"])
    for r in rows:
        ws.append([r.model_name, float(r.input_price_per_1m), float(r.output_price_per_1m),
                    float(r.cache_read_price_per_1m or 0), str(r.effective_from)])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=model_prices.xlsx"})
