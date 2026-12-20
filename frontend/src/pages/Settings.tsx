import { useEffect, useState } from "react";
import Spinner from "../components/Spinner";
import { api } from "../services/api";
import type { ModelStatusOut, SettingsOut } from "../types/api";

export default function Settings() {
  const [settings, setSettings] = useState<SettingsOut | null>(null);
  const [model, setModel] = useState<ModelStatusOut | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloading, setReloading] = useState(false);

  const load = () => {
    api.getSettings().then(setSettings).catch((e) => setError(e.message));
    api.modelStatus().then(setModel).catch(() => undefined);
  };

  useEffect(load, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!settings) return <Spinner label="Loading settings…" />;

  const update = <K extends keyof SettingsOut>(key: K, value: SettingsOut[K]) => {
    setSettings({ ...settings, [key]: value });
    setSaved(false);
  };

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      const updated = await api.updateSettings(settings);
      setSettings(updated);
      setSaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  const reloadModel = async () => {
    setReloading(true);
    try {
      setModel(await api.modelReload());
    } finally {
      setReloading(false);
    }
  };

  return (
    <div>
      <div className="topbar">
        <h1>Settings</h1>
      </div>

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <div className="card">
          <div className="section-title">Decision Policy &amp; Inference</div>
          <p style={{ fontSize: 12, color: "var(--text-faint)", marginTop: -6 }}>
            These are demonstration defaults, not certified factory tolerances. Changes take effect on the next
            inspection.
          </p>

          <div className="form-row">
            <label>Confidence threshold ({settings.confidence_threshold.toFixed(2)})</label>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={settings.confidence_threshold}
              onChange={(e) => update("confidence_threshold", parseFloat(e.target.value))}
            />
            <span className="hint">Detections below this confidence are discarded before any decision is made.</span>
          </div>

          <div className="form-row">
            <label>IoU threshold ({settings.iou_threshold.toFixed(2)})</label>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={settings.iou_threshold}
              onChange={(e) => update("iou_threshold", parseFloat(e.target.value))}
            />
            <span className="hint">Non-max suppression overlap threshold used by the model.</span>
          </div>

          <div className="form-row">
            <label>Inference image size</label>
            <input type="number" min={0} max={1920} step={32} value={settings.image_size} onChange={(e) => update("image_size", parseInt(e.target.value || "0"))} />
            <span className="hint">
              0 = automatic: the size the active model was trained at
              {model?.train_imgsz ? ` (${model.train_imgsz} px)` : ""}. Running a model at a different size changes how large defects look to it.
            </span>
          </div>

          <div className="form-row">
            <label>Reject-policy classes (comma separated)</label>
            <input
              value={settings.reject_classes.join(", ")}
              onChange={(e) => update("reject_classes", splitList(e.target.value))}
              placeholder="e.g. scratch, dent, crack"
            />
            <span className="hint">A detection in one of these classes above the reject-confidence triggers REJECT.</span>
          </div>

          <div className="form-row">
            <label>Reject minimum confidence ({settings.reject_min_confidence.toFixed(2)})</label>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={settings.reject_min_confidence}
              onChange={(e) => update("reject_min_confidence", parseFloat(e.target.value))}
            />
          </div>

          <div className="form-row">
            <label>Review-policy classes (comma separated)</label>
            <input
              value={settings.review_classes.join(", ")}
              onChange={(e) => update("review_classes", splitList(e.target.value))}
              placeholder="e.g. unknown_mark"
            />
          </div>

          <div className="form-row">
            <label>Default product type</label>
            <input value={settings.product_type_default} onChange={(e) => update("product_type_default", e.target.value)} />
          </div>

          <div className="form-row">
            <label>Max upload size (MB)</label>
            <input type="number" min={1} max={200} value={settings.max_upload_size_mb} onChange={(e) => update("max_upload_size_mb", parseInt(e.target.value || "15"))} />
          </div>

          <div className="form-row">
            <label>Data retention (days, 0 = keep forever)</label>
            <input type="number" min={0} max={3650} value={settings.data_retention_days} onChange={(e) => update("data_retention_days", parseInt(e.target.value || "0"))} />
            <span className="hint">Not automatically enforced yet in this MVP — recorded here for future cleanup jobs.</span>
          </div>

          {error && <div className="alert alert-error">{error}</div>}
          <button className="btn btn-primary" onClick={save} disabled={saving}>
            {saving ? "Saving…" : "Save Settings"}
          </button>
          {saved && <span style={{ marginLeft: 10, color: "var(--pass)", fontSize: 13 }}>Saved.</span>}
        </div>

        <div className="card">
          <div className="section-title">Active Model</div>
          {model ? (
            <>
              <dl className="kv">
                <dt>Installed</dt>
                <dd>{model.installed ? "Yes" : "No"}</dd>
                <dt>Filename</dt>
                <dd>{model.filename ?? "—"}</dd>
                <dt>Path</dt>
                <dd style={{ wordBreak: "break-all" }}>{model.path ?? "—"}</dd>
                <dt>Format</dt>
                <dd>{model.format ?? "—"}</dd>
                <dt>Task</dt>
                <dd>{model.task ?? "—"}</dd>
                <dt>Version</dt>
                <dd>{model.version ?? "—"}</dd>
                <dt>Device</dt>
                <dd>{model.device}</dd>
                <dt>Backend</dt>
                <dd>{model.backend}</dd>
                <dt>Type</dt>
                <dd>{model.is_demo ? "Demo (general objects — not defects)" : "Trained defect model"}</dd>
                {model.error && (
                  <>
                    <dt>Error</dt>
                    <dd style={{ color: "var(--reject)" }}>{model.error}</dd>
                  </>
                )}
              </dl>
              <p className="hint" style={{ marginTop: 10 }}>
                To install a real defect model, place a trained YOLO checkpoint at <code>models/defect_model.pt</code>{" "}
                and reload it below. See <code>models/README.md</code> and <code>docs/DATASET_GUIDE.md</code>.
              </p>
              <button className="btn" onClick={reloadModel} disabled={reloading}>
                {reloading ? "Reloading…" : "Reload Model"}
              </button>
            </>
          ) : (
            <Spinner />
          )}
        </div>
      </div>
    </div>
  );
}

function splitList(value: string): string[] {
  return value
    .split(",")
    .map((v) => v.trim())
    .filter(Boolean);
}
