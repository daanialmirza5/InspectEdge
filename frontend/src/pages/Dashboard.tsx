import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import DecisionBadge from "../components/DecisionBadge";
import EmptyState from "../components/EmptyState";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { api } from "../services/api";
import type { AnalyticsDefects, AnalyticsSummary, HealthOut, InspectionListItem, ModelStatusOut } from "../types/api";

export default function Dashboard() {
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [defects, setDefects] = useState<AnalyticsDefects | null>(null);
  const [recent, setRecent] = useState<InspectionListItem[] | null>(null);
  const [model, setModel] = useState<ModelStatusOut | null>(null);
  const [health, setHealth] = useState<HealthOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.analyticsSummary(),
      api.analyticsDefects(),
      api.listInspections({ page: 1, page_size: 5 }),
      api.modelStatus(),
      api.health(),
    ])
      .then(([s, d, r, m, h]) => {
        setSummary(s);
        setDefects(d);
        setRecent(r.items);
        setModel(m);
        setHealth(h);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="alert alert-error">Failed to load dashboard: {error}</div>;
  if (!summary || !recent) return <Spinner label="Loading dashboard…" />;

  const chartData = (defects?.by_class ?? []).slice(0, 8).map((d) => ({ name: d.class_name, count: d.count }));

  return (
    <div>
      <div className="topbar">
        <h1>Dashboard</h1>
        <Link to="/inspect" className="btn btn-primary">
          + New Inspection
        </Link>
      </div>

      {model && model.installed && model.is_demo && (
        <div className="demo-banner">
          Running on the <strong>demo COCO object-detection model</strong> — it recognizes general objects (people,
          bottles, laptops, etc.), not manufacturing defects. Install a trained defect model in{" "}
          <code>models/defect_model.pt</code> for real inspection results. See Settings for details.
        </div>
      )}
      {model && !model.installed && (
        <div className="alert alert-warn">
          No inference model is installed. Every inspection will return <strong>REVIEW</strong> pending manual
          check. See <code>models/README.md</code> to install one.
        </div>
      )}
      {health && health.status !== "ok" && <div className="alert alert-error">Backend health check reports issues.</div>}

      <div className="grid grid-stats" style={{ marginBottom: 20 }}>
        <StatCard label="Total Inspections" value={summary.total_inspections} />
        <StatCard label="Pass" value={summary.pass_count} />
        <StatCard label="Review" value={summary.review_count} />
        <StatCard label="Reject" value={summary.reject_count} />
        <StatCard label="Defects Found" value={summary.total_detections} />
        <StatCard
          label="Avg Processing Time"
          value={summary.total_inspections ? `${summary.avg_processing_time_ms.toFixed(0)} ms` : "—"}
        />
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="section-title">Recent Inspections</div>
          {recent.length === 0 ? (
            <EmptyState icon="□" title="No inspections yet">
              Run your first inspection to see it here.
            </EmptyState>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Time</th>
                  <th>Source</th>
                  <th>Decision</th>
                  <th>Detections</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((r) => (
                  <RecentRow key={r.id} item={r} />
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="card">
          <div className="section-title">Defect Distribution</div>
          {chartData.length === 0 ? (
            <EmptyState icon="▭" title="No detections yet" />
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={chartData} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a3947" horizontal={false} />
                <XAxis type="number" stroke="#8fa1b3" fontSize={11} allowDecimals={false} />
                <YAxis type="category" dataKey="name" stroke="#8fa1b3" fontSize={11} width={90} />
                <Tooltip contentStyle={{ background: "#1a2632", border: "1px solid #2a3947", fontSize: 12 }} />
                <Bar dataKey="count" fill="#3b9eff" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="grid grid-2" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="section-title">Model Status</div>
          {model ? (
            <dl className="kv">
              <dt>Installed</dt>
              <dd>{model.installed ? "Yes" : "No"}</dd>
              <dt>Name</dt>
              <dd>{model.name ?? "—"}</dd>
              <dt>Type</dt>
              <dd>{model.is_demo ? "Demo (general objects)" : "Trained defect model"}</dd>
              <dt>Task</dt>
              <dd>{model.task ?? "—"}</dd>
              <dt>Device</dt>
              <dd>{model.device}</dd>
              {model.error && (
                <>
                  <dt>Error</dt>
                  <dd style={{ color: "var(--reject)" }}>{model.error}</dd>
                </>
              )}
            </dl>
          ) : (
            <Spinner />
          )}
        </div>
        <div className="card">
          <div className="section-title">Backend Health</div>
          {health ? (
            <dl className="kv">
              <dt>Status</dt>
              <dd>{health.status}</dd>
              <dt>Database</dt>
              <dd>{health.database}</dd>
              <dt>Version</dt>
              <dd>{health.version}</dd>
            </dl>
          ) : (
            <Spinner />
          )}
        </div>
      </div>
    </div>
  );
}

function RecentRow({ item }: { item: InspectionListItem }) {
  return (
    <tr>
      <td>
        <Link to={`/inspections/${item.id}`}>{item.id.slice(0, 8)}</Link>
      </td>
      <td>{new Date(item.created_at).toLocaleString()}</td>
      <td>{item.source_type}</td>
      <td>
        <DecisionBadge decision={item.decision} />
      </td>
      <td>{item.detection_count}</td>
    </tr>
  );
}
