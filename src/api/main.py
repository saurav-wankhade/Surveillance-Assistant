
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import (
    agent,
    videos,
    observations,
    events,
    dashboard,
)

app = FastAPI(
    title="Surveillance Intelligence API",
    description="API for accessing processed surveillance video intelligence.",
    version="1.0.0",
)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://surveillance-assistant-orcin.vercel.app",
]

frontend_url = os.getenv("FRONTEND_URL", "").rstrip("/")
if frontend_url and frontend_url not in allowed_origins:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(observations.router)
app.include_router(events.router)
app.include_router(dashboard.router)
app.include_router(agent.router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Surveillance Intelligence API",
    }
