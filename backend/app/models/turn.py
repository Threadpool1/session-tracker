from sqlalchemy import Column, BigInteger, String, Integer, DateTime, JSON, SmallInteger
from app.core.database import Base


class Turn(Base):
    __tablename__ = "turn"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, nullable=False)
    turn_index = Column(Integer, nullable=False)
    model = Column(String(100))
    role = Column(String(20))
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration_ms = Column(Integer)
    input_tokens = Column(Integer)
    output_tokens = Column(Integer)
    cache_read_tokens = Column(Integer, default=0)
    cache_creation_tokens = Column(Integer, default=0)
    cache_hit = Column(SmallInteger, default=0)
    thinking_enabled = Column(SmallInteger, default=0)
    tool_calls_count = Column(Integer, default=0)
    tool_write = Column(Integer, default=0)
    tool_edit = Column(Integer, default=0)
    tool_bash = Column(Integer, default=0)
    tool_read = Column(Integer, default=0)
    turn_metadata = Column(JSON)
