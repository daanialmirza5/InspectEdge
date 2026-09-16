from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.analytics import AnalyticsDefects, AnalyticsSummary, AnalyticsTrends
from app.services import analytics_service
from app.services.inference import engine

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def summary(db: Session = Depends(get_db)) -> AnalyticsSummary:
    return AnalyticsSummary(**analytics_service.summary(db, model_installed=engine.available))


@router.get("/defects", response_model=AnalyticsDefects)
def defects(db: Session = Depends(get_db)) -> AnalyticsDefects:
    return AnalyticsDefects(by_class=analytics_service.defects_by_class(db))


@router.get("/trends", response_model=AnalyticsTrends)
def trends(db: Session = Depends(get_db), days: int = 30) -> AnalyticsTrends:
    return AnalyticsTrends(points=analytics_service.trends(db, days=days))
