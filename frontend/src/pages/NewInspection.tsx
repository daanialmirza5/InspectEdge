import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import Spinner from "../components/Spinner";
import { ApiError, api } from "../services/api";
import type { CameraStatusOut } from "../types/api";

type Tab = "image" | "video" | "camera";

export default function NewInspection() {
  const [tab, setTab] = useState<Tab>("image");
  return (
    <div>
      <div className="topbar">
        <h1>New Inspection</h1>
      </div>
      <div className="tabs">
        <div className={"tab" + (tab === "image" ? " active" : "")} onClick={() => setTab("image")}>
          Image
        </div>
        <div className={"tab" + (tab === "video" ? " active" : "")} onClick={() => setTab("video")}>
          Video
        </div>
        <div className={"tab" + (tab === "camera" ? " active" : "")} onClick={() => setTab("camera")}>
          Live Camera
        </div>
      </div>
      {tab === "image" && <ImageInspectionForm />}
      {tab === "video" && <VideoInspectionForm />}
      {tab === "camera" && <CameraInspectionForm />}
    </div>
  );
}

function ImageInspectionForm() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [productType, setProductType] = useState("generic");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const navigate = useNavigate();

  const onFile = (f: File | null) => {
    setError(null);
    setFile(f);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(f ? URL.createObjectURL(f) : null);
  };

  const submit = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api.inspectImage(file, productType);
      navigate(`/inspections/${result.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Inspection failed. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card" style={{ maxWidth: 640 }}>
      <div
        className={"dropzone" + (dragActive ? " active" : "")}
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          const f = e.dataTransfer.files?.[0];
          if (f) onFile(f);
        }}
        onClick={() => document.getElementById("image-input")?.click()}
      >
        {preview ? (
          <img src={preview} alt="preview" style={{ maxHeight: 240, borderRadius: 6 }} />
        ) : (
          <div>
            <div style={{ fontSize: 28 }}>⬆</div>
            <div>Click or drag a JPG / PNG / BMP image here</div>
          </div>
        )}
        <input
          id="image-input"
          type="file"
          accept=".jpg,.jpeg,.png,.bmp"
          hidden
          onChange={(e) => onFile(e.target.files?.[0] ?? null)}
        />
      </div>

      <div className="form-row" style={{ marginTop: 16 }}>
        <label htmlFor="product-type">Product type</label>
        <input id="product-type" value={productType} onChange={(e) => setProductType(e.target.value)} placeholder="generic" />
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <button className="btn btn-primary" disabled={!file || busy} onClick={submit}>
        {busy ? <Spinner label="Running inspection…" /> : "Run Inspection"}
      </button>
    </div>
  );
}

function VideoInspectionForm() {
  const [file, setFile] = useState<File | null>(null);
  const [productType, setProductType] = useState("generic");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const submit = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api.inspectVideo(file, productType);
      navigate(`/inspections/${result.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Video inspection failed. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card" style={{ maxWidth: 640 }}>
      <div className="alert alert-info">
        The video is processed as a bounded batch job: a limited number of frames are sampled evenly across the
        clip and run through the same inference pipeline as images. The strongest-detection sampled frame is saved
        as the annotated evidence image (not a re-encoded output video — this server's OpenCV build can't produce
        one that plays back in a browser). This is <strong>offline batch processing</strong>, not a live stream,
        and the request blocks until it finishes — keep test clips short.
      </div>
      <div className="form-row">
        <label htmlFor="video-input">Video file (MP4 / AVI / MOV / MKV)</label>
        <input id="video-input" type="file" accept=".mp4,.avi,.mov,.mkv" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </div>
      <div className="form-row">
        <label htmlFor="product-type-v">Product type</label>
        <input id="product-type-v" value={productType} onChange={(e) => setProductType(e.target.value)} placeholder="generic" />
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      <button className="btn btn-primary" disabled={!file || busy} onClick={submit}>
        {busy ? <Spinner label="Processing video… this can take a while" /> : "Run Video Inspection"}
      </button>
    </div>
  );
}

function CameraInspectionForm() {
  const [status, setStatus] = useState<CameraStatusOut | null>(null);
  const [productType, setProductType] = useState("generic");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastId, setLastId] = useState<string | null>(null);
  const mounted = useRef(true);
  const navigate = useNavigate();

  useEffect(() => {
    mounted.current = true;
    api
      .cameraStatus(0)
      .then((s) => mounted.current && setStatus(s))
      .catch(() => mounted.current && setStatus({ available: false, index: 0, error: "Could not reach backend." }));
    return () => {
      mounted.current = false;
    };
  }, []);

  const capture = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await api.inspectCamera(0, productType);
      setLastId(result.id);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Camera capture failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card" style={{ maxWidth: 640 }}>
      <div className="alert alert-info">
        Live Camera captures <strong>one fresh frame per click</strong> from a camera attached to the machine
        running the backend (via OpenCV), then runs it through the same inspection pipeline. It is not a
        continuous video stream in this MVP — click "Capture &amp; Inspect" repeatedly for a pseudo-live loop.
      </div>

      {status === null && <Spinner label="Checking camera…" />}
      {status && !status.available && <div className="alert alert-warn">No camera available: {status.error}</div>}
      {status && status.available && <div className="alert alert-info">Camera detected at index {status.index}.</div>}

      <div className="form-row">
        <label htmlFor="product-type-c">Product type</label>
        <input id="product-type-c" value={productType} onChange={(e) => setProductType(e.target.value)} placeholder="generic" />
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div style={{ display: "flex", gap: 10 }}>
        <button className="btn btn-primary" disabled={!status?.available || busy} onClick={capture}>
          {busy ? <Spinner label="Capturing…" /> : "Capture & Inspect"}
        </button>
        {lastId && (
          <button className="btn" onClick={() => navigate(`/inspections/${lastId}`)}>
            View last result
          </button>
        )}
      </div>
    </div>
  );
}
