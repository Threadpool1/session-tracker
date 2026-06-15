from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


class ModelPriceRead(BaseModel):
    id: int
    model_name: str
    input_price_per_1m: float
    output_price_per_1m: float
    cache_read_price_per_1m: Optional[float] = None
    effective_from: date

    class Config:
        from_attributes = True


class ModelPriceCreate(BaseModel):
    model_name: str
    input_price_per_1m: float
    output_price_per_1m: float
    cache_read_price_per_1m: Optional[float] = None
    effective_from: date


class ModelPriceUpdate(BaseModel):
    model_name: Optional[str] = None
    input_price_per_1m: Optional[float] = None
    output_price_per_1m: Optional[float] = None
    cache_read_price_per_1m: Optional[float] = None
    effective_from: Optional[date] = None


class ModelPriceImportResult(BaseModel):
    imported: int = 0
    skipped: int = 0
    errors: list[str] = []
