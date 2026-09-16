from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_inspections: int
    pass_count: int
    review_count: int
    reject_count: int
    error_count: int
    total_detections: int
    defect_rate: float  # (reject_count / total_inspections)
    avg_processing_time_ms: float
    model_installed: bool


class DefectClassCount(BaseModel):
    class_name: str
    count: int


class AnalyticsDefects(BaseModel):
    by_class: list[DefectClassCount]


class TrendPoint(BaseModel):
    date: str
    total: int
    pass_count: int
    review_count: int
    reject_count: int


class AnalyticsTrends(BaseModel):
    points: list[TrendPoint]
