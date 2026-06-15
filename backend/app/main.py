from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import projects, sessions, turns, skills, events, models_stats, model_prices, files, stats

app = FastAPI(title="Session Tracker API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(projects.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")
app.include_router(turns.router, prefix="/api/v1")
app.include_router(skills.router, prefix="/api/v1")
app.include_router(events.router, prefix="/api/v1")
app.include_router(models_stats.router, prefix="/api/v1")
app.include_router(model_prices.router, prefix="/api/v1")
app.include_router(files.router, prefix="/api/v1")
app.include_router(stats.router, prefix="/api/v1")
