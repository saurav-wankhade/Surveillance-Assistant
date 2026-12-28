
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

# CORS configuration for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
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
