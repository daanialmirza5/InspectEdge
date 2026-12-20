from pydantic import BaseModel


class HealthOut(BaseModel):
    status: str
    database: str
    timestamp: str
    version: str


class ModelStatusOut(BaseModel):
    installed: bool
    is_demo: bool
    name: str | None
    filename: str | None
    path: str | None
    format: str | None
    task: str | None
    version: str | None
    device: str
    backend: str
    loaded: bool
    error: str | None
    class_names: list[str] = []
    train_imgsz: int | None = None


class CameraStatusOut(BaseModel):
    available: bool
    index: int
    error: str | None = None
