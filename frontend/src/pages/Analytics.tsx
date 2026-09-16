import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import EmptyState from "../components/EmptyState";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { api } from "../services/api";
import type { AnalyticsDefects, AnalyticsSummary, AnalyticsTrends } from "../types/api";

export default function Analytics() {
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [defects, setDefects] = useState<AnalyticsDefects | null>(null);
  const [trends, setTrends] = useState<AnalyticsTrends | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.analyticsSummary(), api.analyticsDefects(), api.analyticsTrends(30)])
      .then(([s, d, t]) => {
        setSummary(s);
        setDefects(d);
        setTrends(t);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!summary || !defects || !trends) return <Spinner label="Loading analytics…" />;

  if (summary.total_inspections === 0) {
    return (
      <div>
        <div className="topbar">
          <h1>Analytics</h1>
        </div>
        <div className="card">
          <EmptyState icon="▭" title="No data yet">
            Run some inspections to see defect analytics, trends, and processing-time statistics here.
          </EmptyState>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="topbar">
        <h1>Analytics</h1>
      </div>

      <div className="grid grid-stats" style={{ marginBottom: 20 }}>
        <StatCard label="Total Inspections" value={summary.total_inspections} />
        <StatCard label="Defect Rate" value={`${(summary.defect_rate * 100).toFixed(1)}%`} sub="share of inspections rejected" />
        <StatCard label="Total Detections" value={summary.total_detections} />
        <StatCard label="Avg Processing Time" value={`${summary.avg_processing_time_ms.toFixed(0)} ms`} />
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="section-title">Inspection Trend (last 30 days with activity)</div>
          {trends.points.length === 0 ? (
            <EmptyState title="No trend data yet" />
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={trends.points}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a3947" />
                <XAxis dataKey="date" stroke="#8fa1b3" fontSize={11} />
                <YAxis stroke="#8fa1b3" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ background: "#1a2632", border: "1px solid #2a3947", fontSize: 12 }} />
                <Line type="monotone" dataKey="pass_count" stroke="#2fb872" name="Pass" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="review_count" stroke="#e0a428" name="Review" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="reject_count" stroke="#e0483e" name="Reject" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="card">
          <div className="section-title">Most Frequent Detected Classes</div>
          {defects.by_class.length === 0 ? (
            <EmptyState title="No detections yet" />
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={defects.by_class.slice(0, 10)} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a3947" horizontal={false} />
                <XAxis type="number" stroke="#8fa1b3" fontSize={11} allowDecimals={false} />
                <YAxis type="category" dataKey="class_name" stroke="#8fa1b3" fontSize={11} width={100} />
                <Tooltip contentStyle={{ background: "#1a2632", border: "1px solid #2a3947", fontSize: 12 }} />
                <Bar dataKey="count" fill="#3b9eff" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </div>
  );
}
