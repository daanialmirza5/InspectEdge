import os
import shutil
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

TMP_DATA = BACKEND_DIR / "tests" / "_tmp_test_data"

# Must be set before `app.config` is first imported anywhere in the test
# session, so each test run gets an isolated DB/storage sandbox instead of
# touching real development data.
os.environ["INSPECTEDGE_DATABASE_URL"] = f"sqlite:///{(TMP_DATA / 'test.db').as_posix()}"
os.environ["INSPECTEDGE_DATA_DIR"] = str(TMP_DATA / "data")
os.environ["INSPECTEDGE_UPLOADS_DIR"] = str(TMP_DATA / "data" / "uploads" / "original")
os.environ["INSPECTEDGE_ANNOTATED_DIR"] = str(TMP_DATA / "data" / "uploads" / "annotated")
# Point at an empty models dir so tests are deterministic and do not depend
# on network access to fetch the demo model; model-unavailable behavior is
# tested explicitly, and a real model can be dropped here to test the
# available path locally.
os.environ["INSPECTEDGE_MODELS_DIR"] = str(TMP_DATA / "models")

if TMP_DATA.exists():
    shutil.rmtree(TMP_DATA)
TMP_DATA.mkdir(parents=True)

from app.database import Base, engine as db_engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_db():
    Base.metadata.drop_all(bind=db_engine)
    init_db()
    yield


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def sample_image_bytes() -> bytes:
    import cv2
    import numpy as np

    img = np.full((120, 160, 3), 200, dtype=np.uint8)
    cv2.rectangle(img, (20, 20), (80, 80), (0, 0, 0), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()
