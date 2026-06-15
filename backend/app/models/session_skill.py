from sqlalchemy import Column, BigInteger, String, Integer, DateTime
from app.core.database import Base


class SessionSkill(Base):
    __tablename__ = "session_skill"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, nullable=False)
    skill_name = Column(String(100), nullable=False)
    skill_description = Column(String(500))
    call_count = Column(Integer, default=1)
    first_call_at = Column(DateTime)
    last_call_at = Column(DateTime)
