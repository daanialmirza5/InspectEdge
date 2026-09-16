import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import DecisionBadge from "../components/DecisionBadge";
import Spinner from "../components/Spinner";
import { api } from "../services/api";
import type { InspectionOut } from "../types/api";

export default function InspectionResult() {
  const { id } = useParams<{ id: string }>();
  const [insp, setInsp] = useState<InspectionOut | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notes, setNotes] = useState("");
  const [savingNotes, setSavingNotes] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!id) return;
    api
      .getInspection(id)
      .then((r) => {
        setInsp(r);
        setNotes(r.notes ?? "");
      })
      .catch((e) => setError(e.message));
  }, [id]);

  if (error) return <div className="alert alert-error">Could not load inspection: {error}</div>;
  if (!insp) return <Spinner label="Loading inspection…" />;

  const saveNotes = async () => {
    if (!id) return;
    setSavingNotes(true);
    try {
      const updated = await api.updateNotes(id, notes);
      setInsp(updated);
    } finally {
      setSavingNotes(false);
    }
  };

  const remove = async () => {
    if (!id) return;
    if (!window.confirm("Permanently delete this inspection and its evidence images? This cannot be undone.")) return;
    await api.deleteInspection(id);
    navigate("/history");
  };

  const isVideo = insp.source_type === "video";

  return (
    <div>
      <div className="topbar">
        <h1>Inspection {insp.id.slice(0, 10)}</h1>
        <div style={{ display: "flex", gap: 10 }}>
          <a className="btn" href={api.reportUrl(insp.id)} target="_blank" rel="noreferrer">
            Export Report (JSON)
          </a>
          <button className="btn btn-danger" onClick={remove}>
            Delete
          </button>
        </div>
      </div>

      {insp.model_is_demo && (
        <div className="demo-banner">
          This result was produced by the <strong>demo COCO object-detection model</strong>, not a validated
          defect detector. Detected classes are general objects; the decision reflects that they are not mapped to
          any defect policy.
        </div>
      )}

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <div className="card">
          <div className="section-title">Evidence</div>
          <div className="image-compare">
            <div className="image-frame">
              {isVideo ? (
                <VideoWithFallback src={insp.original_image_url} />
              ) : (
                <img src={insp.original_image_url} alt="original" />
              )}
              <div className="caption">Original{isVideo ? " video" : ""}</div>
            </div>
            <div className="image-frame">
              {insp.annotated_image_url ? (
                <img src={insp.annotated_image_url} alt="annotated" />
              ) : (
                <div style={{ padding: 30, textAlign: "center", color: "var(--text-dim)", border: "1px dashed var(--border)", borderRadius: 8 }}>
                  No annotated evidence (model unavailable)
                </div>
              )}
              <div className="caption">
                {isVideo ? `Annotated (strongest-detection frame of ${insp.frames_processed ?? "?"} sampled)` : "Annotated"}
              </div>
            </div>
          </div>

          <div className="section-title" style={{ marginTop: 20 }}>
            Detections ({insp.detections.length})
          </div>
          {insp.detections.length === 0 ? (
            <p style={{ color: "var(--text-dim)", fontSize: 13 }}>No detections above the confidence threshold.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Class</th>
                  <th>Confidence</th>
                  <th>Severity</th>
                  <th>Bounding Box</th>
                </tr>
              </thead>
              <tbody>
                {insp.detections.map((d) => (
                  <tr key={d.id}>
                    <td>{d.class_name}</td>
                    <td>{(d.confidence * 100).toFixed(1)}%</td>
                    <td className={`badge-severity-${d.severity}`}>{d.severity}</td>
                    <td>
                      [{d.bbox.x1.toFixed(0)}, {d.bbox.y1.toFixed(0)}, {d.bbox.x2.toFixed(0)}, {d.bbox.y2.toFixed(0)}]
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div className="card">
            <div className="section-title">Decision</div>
            <div style={{ marginBottom: 8 }}>
              <DecisionBadge decision={insp.decision} />
            </div>
            <p style={{ fontSize: 13, color: "var(--text-dim)" }}>{insp.decision_reason}</p>
            <p style={{ fontSize: 11, color: "var(--text-faint)" }}>Policy version {insp.policy_version}</p>
          </div>

          <div className="card">
            <div className="section-title">Details</div>
            <dl className="kv">
              <dt>Created</dt>
              <dd>{new Date(insp.created_at).toLocaleString()}</dd>
              <dt>Source</dt>
              <dd>{insp.source_type}</dd>
              <dt>Product type</dt>
              <dd>{insp.product_type}</dd>
              <dt>Model</dt>
              <dd>
                {insp.model_name} ({insp.model_version})
              </dd>
              <dt>Processing time</dt>
              <dd>{insp.processing_time_ms.toFixed(0)} ms</dd>
              <dt>Image size</dt>
              <dd>
                {insp.image_width} × {insp.image_height}
              </dd>
              {insp.frames_processed != null && (
                <>
                  <dt>Frames processed</dt>
                  <dd>{insp.frames_processed}</dd>
                </>
              )}
              <dt>Status</dt>
              <dd>{insp.status}</dd>
            </dl>
          </div>

          <div className="card">
            <div className="section-title">Notes</div>
            <textarea rows={4} style={{ width: "100%" }} value={notes} onChange={(e) => setNotes(e.target.value)} />
            <button className="btn" style={{ marginTop: 8 }} onClick={saveNotes} disabled={savingNotes}>
              {savingNotes ? "Saving…" : "Save Notes"}
            </button>
          </div>
        </div>
      </div>

      <p style={{ marginTop: 20 }}>
        <Link to="/history">← Back to history</Link>
      </p>
    </div>
  );
}

function VideoWithFallback({ src }: { src: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) {
    return (
      <div style={{ padding: 30, textAlign: "center", color: "var(--text-dim)", border: "1px dashed var(--border)", borderRadius: 8 }}>
        This browser can't play this video's codec/container.{" "}
        <a href={src} target="_blank" rel="noreferrer">
          Download it
        </a>{" "}
        to view instead.
      </div>
    );
  }
  return <video src={src} controls onError={() => setFailed(true)} />;
}
