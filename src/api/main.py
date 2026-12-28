
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import (
    auth,
    agent,
    videos,
    observations,
    events,
    dashboard,
    intelligence,
)

app = FastAPI(
    title="Surveillance Intelligence API",
    description="API for accessing processed surveillance video intelligence.",
    version="1.0.0",
)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://saurav-surveillance-assistant.vercel.app",
]

frontend_url = os.getenv("FRONTEND_URL", "").rstrip("/")

if frontend_url and frontend_url not in allowed_origins:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)

app.include_router(auth.router)
app.include_router(videos.router)
app.include_router(observations.router)
app.include_router(events.router)
app.include_router(dashboard.router)
app.include_router(intelligence.router)
app.include_router(agent.router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Surveillance Intelligence API",
    }
