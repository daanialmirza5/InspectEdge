from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import analytics, health, inspect, inspections, model, reports, settings as settings_api
from app.config import settings
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="InspectEdge API",
    description="AI Industrial Defect Detection & Quality Control - backend API.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Never leak stack traces to clients; log server-side only.
    import logging

    logging.getLogger("inspectedge").exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


app.include_router(health.router, prefix="/api")
app.include_router(model.router, prefix="/api")
app.include_router(settings_api.router, prefix="/api")
app.include_router(inspect.router, prefix="/api")
app.include_router(inspections.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(reports.router, prefix="/api")


@app.get("/api")
def root() -> dict:
    return {"name": settings.app_name, "status": "running", "docs": "/docs"}
