# InspectEdge

[![CI](https://github.com/daanialmirza5/InspectEdge/actions/workflows/ci.yml/badge.svg)](https://github.com/daanialmirza5/InspectEdge/actions/workflows/ci.yml)
[![Browser demo](https://github.com/daanialmirza5/InspectEdge/actions/workflows/demo.yml/badge.svg)](https://github.com/daanialmirza5/InspectEdge/actions/workflows/demo.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Computer-vision inspection for manufacturing: a YOLO detector finds surface defects, an explicit
accept / review / reject policy decides what happens to the part, and every decision is stored with
its evidence in a searchable audit history (FastAPI + React).

**Try the trained model in your browser: https://daanialmirza5.github.io/InspectEdge/**
It runs on your device with ONNX Runtime Web; nothing is uploaded.

| Trained model | Held-out test split (180 images, 420 boxes) |
|---|---|
| YOLOv8n fine-tuned on NEU-DET steel surface defects, trained on free GitHub Actions runners ([model card](docs/MODEL_CARD.md)) | mAP50 0.715, mAP50-95 0.417. Weak on crazing (AP50 0.30) and rolled-in scale (0.57). |

The demo build exports the weights to ONNX, scores the ONNX file on the same test split, and checks in
Chromium that the page finds the same boxes as the Python model before it deploys ([demo/](demo/)).

---

## Table of Contents

- [Overview & Problem Statement](#overview--problem-statement)
- [System Architecture](#system-architecture)
- [Key Features](#key-features)
- [Visual Walkthrough & Screenshots](#visual-walkthrough--screenshots)
- [Trained Defect Model (NEU-DET)](#trained-defect-model-neu-det)
- [Honesty & Model Transparency Statement](#honesty--model-transparency-statement)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [Model Training & Export Pipeline](#model-training--export-pipeline)
- [Dataset Guide](#dataset-guide)
- [API Reference](#api-reference)
- [Testing & Quality Assurance](#testing--quality-assurance)
- [Known Limitations & Design Tradeoffs](#known-limitations--design-tradeoffs)
- [Author & License](#author--license)

---

## Overview & Problem Statement

Manufacturing quality control relies heavily on manual visual inspection, which is slow, fatigue-prone, and inconsistent across human operators. **InspectEdge** provides automated, computer-vision-assisted visual inspection designed for edge and workstation deployment.

InspectEdge accepts product imagery (direct upload, video batch processing, or server-side camera capture), executes local YOLO object/defect detection, applies configurable decision policies, annotates visual evidence with bounding boxes and confidence scores, and maintains an auditable SQLite inspection history with operational analytics.

### Target Users
- **Quality Inspectors**: Upload or capture product images/videos, review detection bounding boxes, inspect decision reasoning, and log operator notes.
- **Quality Managers**: Analyze aggregate defect distributions, monitor pass/reject trends, query historical inspections, and export audit reports (CSV/JSON).
- **Plant Operators**: Configure confidence/IoU thresholds, manage reject/review class policies, and monitor real-time inference model health.

---

## System Architecture

```mermaid
flowchart TD
    subgraph Client ["Client Layer (Browser)"]
        UI["React 19 + TypeScript (Vite)"]
        Router["React Router v7"]
        Charts["Recharts Analytics"]
    end

    subgraph API ["Application Server (FastAPI)"]
        Endpoints["REST API Endpoints\n(/api/inspect, /api/inspections, /api/analytics, /api/settings)"]
        Preprocess["OpenCV Preprocessing & Quality Assessment"]
        DecisionEngine["Rule-Based Decision Engine\n(PASS / REVIEW / REJECT)"]
        Reports["Report Generator (CSV / JSON)"]
    end

    subgraph ML ["Inference & Model Layer"]
        YOLO["Ultralytics YOLO Engine (PyTorch / ONNX)"]
        ModelStorage[("Model Registry\nmodels/defect_model.pt\nmodels/yolov8n.pt")]
    end

    subgraph Persistence ["Storage & Data Layer"]
        DB[(SQLite Database\ninspectedge.db)]
        Uploads["File Storage\ndata/uploads/original\ndata/uploads/annotated"]
    end

    UI <--> Endpoints
    Endpoints --> Preprocess
    Preprocess --> YOLO
    YOLO <--> ModelStorage
    YOLO --> DecisionEngine
    DecisionEngine --> DB
    DecisionEngine --> Uploads
    Endpoints <--> DB
```

### Component Breakdown
- **Frontend** (`frontend/`): React 19 SPA built with Vite, TypeScript, Lucide-style SVG icons, Recharts for data visualization, and responsive dark-mode styling.
- **Backend** (`backend/`): FastAPI asynchronous application providing REST endpoints, Pydantic validation, OpenCV image decoding/resizing/quality scoring, and structured error handling.
- **Decision Engine** (`backend/app/services/decision_engine.py`): Deterministic evaluation engine mapping raw detections against configurable policy classes and confidence thresholds into `PASS`, `REVIEW`, or `REJECT`.
- **Inference Engine** (`backend/app/services/inference.py`): Thread-safe YOLO model manager supporting hot-reloading, format auto-detection, fallback handling, and evidence bounding-box drawing.
- **ML Pipeline** (`ml/`): Standalone Python tooling for dataset validation (`dataset_checks.py`), model training (`train.py`), metric validation (`validate.py`), and ONNX/Engine export (`export.py`).

---

## Key Features

- **Real-Time YOLO Inference**: Processes uploaded product images and sampled video frames through YOLOv8 neural networks.
- **Transparent Decision Engine**: Evaluates detections against strict user-configured policies:
  - `PASS`: No defect detections meeting or exceeding the threshold.
  - `REJECT`: High-confidence detections matching configured rejection classes.
  - `REVIEW`: Ambiguous detections, unmapped classes, quality warnings, or model fallback conditions.
- **Visual Evidence Annotation**: Automatically draws localized bounding boxes, defect labels, confidence percentages, and timestamps onto original imagery.
- **Batch Video Inspection**: Evenly samples frames across uploaded inspection videos, runs batch inference, and preserves representative annotated keyframes.
- **Interactive Analytics**: Real-time pass/review/reject rate breakdowns, defect class distribution charts, daily volume trends, and latency metrics.
- **Searchable Inspection Audit**: Filter inspections by decision status, product type, date range, or inspection ID with pagination and one-click deletion.
- **Dynamic Configuration**: Adjust confidence thresholds, IoU limits, reject/review classes, and upload size limits in real time without restarting the server.
- **Data Export**: Comprehensive CSV export of entire inspection archives and granular JSON metadata export per inspection.

---

## Visual Walkthrough & Screenshots

All screenshots below are captured directly from the live, working InspectEdge application:

### 1. Operations Dashboard
*Real-time overview of inspection counts, decision distribution, defect breakdown, and active model health.*
![Operations Dashboard](docs/screenshots/01_dashboard.png)

---

### 2. New Inspection Upload & Ingestion
*Intuitive drag-and-drop file upload supporting images, video batches, and camera frame captures.*
![New Inspection](docs/screenshots/02_new_inspection.png)

---

### 3. Inspection Result & Annotated Evidence
*Detailed inspection report displaying bounding box localization, confidence scoring, transparent decision rationale, and processing latency.*
![Inspection Result](docs/screenshots/03_inspection_result.png)

---

### 4. Inspection History & Audit Trail
*Searchable and filterable record table with date, status, defect count, and quick navigation.*
![Inspection History](docs/screenshots/04_history.png)

---

### 5. Manufacturing Analytics
*Defect class frequency analysis, volume trends, and quality pass-rate metrics.*
![Manufacturing Analytics](docs/screenshots/05_analytics.png)

---

### 6. Dynamic System Settings
*Configurable confidence thresholds, policy class mapping, and operational parameters.*
![System Settings](docs/screenshots/06_settings.png)

---

## Trained Defect Model (NEU-DET)

A real defect model is published with the project: YOLOv8-nano fine-tuned on the NEU steel
surface defect dataset (6 classes), trained on GitHub Actions CPU runners
([workflow](.github/workflows/train.yml), [run 50679540147](https://github.com/daanialmirza5/InspectEdge/actions/runs/50679540147)).

On the held-out test split: mAP50 **0.715**, mAP50-95 **0.417**, precision 0.646, recall 0.694.
Per-class results, data licence, training settings and limits are in the
[model card](docs/MODEL_CARD.md).

```bash
python ml/download_model.py      # verifies the SHA-256 and installs models/defect_model.pt
```

---

## Honesty & Model Transparency Statement

InspectEdge is engineered with zero fabricated results:

1. **Demo Model Fallback**: Without `models/defect_model.pt`, the app falls back to a general-purpose COCO object detector (`yolov8n.pt`), used strictly to exercise the end-to-end data pipeline. It is **not** a defect model. Install the trained NEU-DET model above for real defect detection. Any result generated with the demo model is explicitly tagged with `model_is_demo: true` and displayed with a warning banner in the user interface.
2. **Missing Model Handling**: If no model weights are present, the system never fabricates a PASS or REJECT; it returns an explicit `REVIEW` status with the reason `"no inference model is installed/loaded"`.
3. **Database-Driven Statistics**: All dashboard figures, defect charts, and analytics are calculated directly from stored SQLite records — fresh installations render clear empty states rather than mock data.
4. **Validation Metrics**: The only accuracy figures claimed are the NEU-DET test-split numbers in the [model card](docs/MODEL_CARD.md), produced by `ml/validate.py` in a public CI run. They describe that dataset only, not your production line.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, React Router v7, Recharts, Modern CSS |
| **Backend** | FastAPI, Python 3.12, Pydantic v2, SQLAlchemy, SQLite, Uvicorn |
| **Computer Vision** | OpenCV (`opencv-python-headless`), NumPy, Pillow |
| **Deep Learning** | Ultralytics YOLOv8, PyTorch |
| **Testing** | Pytest, AnyIO, Vitest, Testing Library, Playwright |

---

## Getting Started

### Prerequisites

- **Python**: Version 3.11 or 3.12
- **Node.js**: Version 20+ with `npm`
- **Git**: Installed and configured

### Backend Setup

1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```

2. Create and activate a virtual environment:
   ```bash
   # Windows
   python -m venv .venv
   .\.venv\Scripts\activate

   # Linux / macOS
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

4. *(Optional)* Configure environment variables:
   ```bash
   cp ../.env.example .env
   ```

5. Launch the FastAPI backend server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

6. Verify backend health:
   ```bash
   curl http://localhost:8000/api/health
   ```
   Interactive Swagger documentation is available at `http://localhost:8000/docs`.

### Frontend Setup

1. Navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```

2. Install Node dependencies:
   ```bash
   npm install
   ```

3. Launch the Vite development server:
   ```bash
   npm run dev
   ```

4. Open `http://localhost:5173` in your browser.

---

## Model Training & Export Pipeline

InspectEdge includes standalone Python scripts in `ml/` for training custom defect detection models.

To reproduce the published NEU-DET model, run the **Train defect model** workflow from the
Actions tab, or locally:

```bash
pip install -r backend/requirements.txt -r ml/requirements.txt
python ml/fetch_neu_det.py --out data/neu_det     # pinned dataset revision
python ml/train.py --data data/neu_det/dataset.yaml --model yolov8n.pt --epochs 100 --imgsz 224 --batch 32 --seed 0
```

For your own dataset:

```bash
# 1. Validate dataset format and bounding box coordinates
python ml/dataset_checks.py --data data/dataset.yaml

# 2. Train custom YOLOv8 model
python ml/train.py --data data/dataset.yaml --epochs 100 --imgsz 640 --model yolov8n.pt

# 3. Evaluate precision, recall, and mAP on test split
python ml/validate.py --data data/dataset.yaml --weights runs/detect/train/weights/best.pt

# 4. Export trained weights for deployment
python ml/export.py --weights runs/detect/train/weights/best.pt --output models/defect_model.pt

# 5. Hot-reload the active model in the running backend
curl -X POST http://localhost:8000/api/model/reload
```

---

## Dataset Guide

For details on dataset preparation, labeling in standard YOLO format (`<class_id> <x_center> <y_center> <width> <height>`), and working with public datasets like NEU-DET, MVTec AD and MVTec LOCO AD, consult [docs/DATASET_GUIDE.md](docs/DATASET_GUIDE.md).

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service and database health status |
| `GET` | `/api/model/status` | Active model metadata, format, and demo status |
| `POST` | `/api/model/reload` | Hot-reload model weights from `models/` |
| `POST` | `/api/inspect/image` | Run visual inspection on uploaded image file |
| `POST` | `/api/inspect/video` | Run batch sampled inspection on video file |
| `POST` | `/api/inspect/camera` | Capture single frame from server-side camera and inspect |
| `GET` | `/api/inspections` | Query inspection history with filtering and pagination |
| `GET` | `/api/inspections/{id}` | Retrieve complete inspection result and detections |
| `DELETE` | `/api/inspections/{id}` | Delete inspection record and associated images |
| `GET` | `/api/inspections/{id}/image/original` | Fetch original uploaded image |
| `GET` | `/api/inspections/{id}/image/annotated` | Fetch annotated evidence image |
| `GET` | `/api/analytics/summary` | Aggregate metrics, defect distribution, and daily volume |
| `GET` | `/api/settings` | Get current runtime thresholds and policy classes |
| `PATCH` | `/api/settings` | Update runtime settings without restarting |
| `GET` | `/api/reports/inspections.csv` | Export all inspections as CSV |

For complete schemas and request/response payloads, refer to [docs/API.md](docs/API.md).

---

## Testing & Quality Assurance

InspectEdge includes automated test suites covering backend API routes, image preprocessing, decision algorithms, and frontend components.

```bash
# Run backend pytest suite (36 tests)
cd backend
pytest -v

# Run frontend vitest suite (9 tests)
cd frontend
npm test

# Verify frontend production build and type checking
cd frontend
npm run build
```

---

## Known Limitations & Design Tradeoffs

- **One trained domain**: The published model covers NEU-DET steel surface defects only. Other products need their own labelled data and training run; without `models/defect_model.pt` the app falls back to the COCO demo model, which detects everyday objects, not defects.
- **Video Inspection**: Video inspection processes bounded, sampled keyframes synchronously to maintain predictable memory usage on edge hardware.
- **Single-Tenant Local Deployment**: Designed for local workstation/edge deployment without multi-tenant authentication or role-based access control.
- **Safety Certification**: InspectEdge is a decision-support and inspection assistance tool; it is not a safety-certified industrial interlock.

---

## Author & License

- **Author**: [daanialmirza5](https://github.com/daanialmirza5)
- **License**: Licensed under the [MIT License](LICENSE).
