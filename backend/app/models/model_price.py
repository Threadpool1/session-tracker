from sqlalchemy import Column, BigInteger, String, Date, Numeric
from app.core.database import Base


class ModelPrice(Base):
    __tablename__ = "model_price"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False)
    input_price_per_1m = Column(Numeric(10, 6), nullable=False)
    output_price_per_1m = Column(Numeric(10, 6), nullable=False)
    cache_read_price_per_1m = Column(Numeric(10, 6))
    effective_from = Column(Date, nullable=False)
