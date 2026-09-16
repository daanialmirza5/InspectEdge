"""Safe file handling helpers: extension/size validation and controlled,
UUID-based storage paths (never trust a client-supplied path or filename)."""
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import settings


class UploadValidationError(Exception):
    pass


def validate_extension(filename: str, allowed: tuple[str, ...]) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in allowed:
        raise UploadValidationError(f"Unsupported file type '{ext or 'unknown'}'. Allowed: {', '.join(allowed)}")
    return ext


def validate_size(size_bytes: int, max_mb: int) -> None:
    max_bytes = max_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise UploadValidationError(f"File too large ({size_bytes / (1024 * 1024):.1f} MB). Max allowed is {max_mb} MB.")
    if size_bytes == 0:
        raise UploadValidationError("Uploaded file is empty.")


def safe_stored_name(ext: str) -> str:
    return f"{uuid.uuid4().hex}{ext}"


async def read_upload(file: UploadFile, allowed_extensions: tuple[str, ...], max_mb: int) -> tuple[bytes, str]:
    ext = validate_extension(file.filename or "", allowed_extensions)
    data = await file.read()
    validate_size(len(data), max_mb)
    return data, ext


def save_bytes(data: bytes, directory: Path, ext: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    name = safe_stored_name(ext)
    path = directory / name
    path.write_bytes(data)
    return path
