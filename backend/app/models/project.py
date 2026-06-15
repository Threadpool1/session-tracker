from sqlalchemy import Column, BigInteger, String, Integer, DateTime, Text, JSON, SmallInteger
from app.core.database import Base


class Project(Base):
    __tablename__ = "project"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_path = Column(String(500), unique=True, nullable=False)
    project_name = Column(String(200))
    workspace_type = Column(String(20), nullable=False)
    project_type = Column(String(50))
    primary_language = Column(String(50))
    build_tool = Column(String(100))
    framework = Column(String(200))
    description = Column(String(1000))
    git_remote = Column(String(500))
    default_branch = Column(String(200))
    module_count = Column(Integer)
    modules_summary = Column(JSON)
    total_files = Column(Integer)
    code_files = Column(Integer)
    has_frontend = Column(SmallInteger)
    has_backend = Column(SmallInteger)
    init_at = Column(DateTime)
    last_session_at = Column(DateTime)
    project_metadata = Column(JSON)
