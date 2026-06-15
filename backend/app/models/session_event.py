from sqlalchemy import Column, BigInteger, String, Integer, DateTime
from app.core.database import Base


class SessionEvent(Base):
    __tablename__ = "session_event"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, nullable=False)
    event_type = Column(String(30), nullable=False)
    event_time = Column(DateTime)
    turn_index = Column(Integer)
    event_detail = Column(String(500))
