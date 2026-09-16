import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import DecisionBadge from "../components/DecisionBadge";
import EmptyState from "../components/EmptyState";
import Spinner from "../components/Spinner";
import { api } from "../services/api";
import type { InspectionListItem } from "../types/api";

const PAGE_SIZE = 20;

export default function History() {
  const [items, setItems] = useState<InspectionListItem[] | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [decision, setDecision] = useState("");
  const [q, setQ] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    api
      .listInspections({
        page,
        page_size: PAGE_SIZE,
        decision: decision || undefined,
        q: q || undefined,
        date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
        date_to: dateTo ? new Date(dateTo).toISOString() : undefined,
      })
      .then((r) => {
        setItems(r.items);
        setTotal(r.total);
      })
      .catch((e) => setError(e.message));
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, [page]);

  const applyFilters = () => {
    setPage(1);
    load();
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div>
      <div className="topbar">
        <h1>Inspection History</h1>
      </div>

      <div className="filters-bar">
        <div className="form-row" style={{ marginBottom: 0 }}>
          <label>Search by ID</label>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="inspection id…" />
        </div>
        <div className="form-row" style={{ marginBottom: 0 }}>
          <label>Decision</label>
          <select value={decision} onChange={(e) => setDecision(e.target.value)}>
            <option value="">All</option>
            <option value="PASS">Pass</option>
            <option value="REVIEW">Review</option>
            <option value="REJECT">Reject</option>
          </select>
        </div>
        <div className="form-row" style={{ marginBottom: 0 }}>
          <label>From</label>
          <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </div>
        <div className="form-row" style={{ marginBottom: 0 }}>
          <label>To</label>
          <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </div>
        <button className="btn btn-primary" onClick={applyFilters}>
          Apply
        </button>
        <a className="btn" href={api.reportsCsvUrl()}>
          Export CSV
        </a>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        {items === null ? (
          <Spinner />
        ) : items.length === 0 ? (
          <EmptyState icon="□" title="No inspections match these filters">
            {total === 0 ? "No inspections have been recorded yet." : "Try adjusting your search or filters."}
          </EmptyState>
        ) : (
          <>
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Time</th>
                  <th>Source</th>
                  <th>Product</th>
                  <th>Decision</th>
                  <th>Detections</th>
                  <th>Time (ms)</th>
                </tr>
              </thead>
              <tbody>
                {items.map((it) => (
                  <tr key={it.id}>
                    <td>
                      <Link to={`/inspections/${it.id}`}>{it.id.slice(0, 8)}</Link>
                    </td>
                    <td>{new Date(it.created_at).toLocaleString()}</td>
                    <td>{it.source_type}</td>
                    <td>{it.product_type}</td>
                    <td>
                      <DecisionBadge decision={it.decision} />
                    </td>
                    <td>{it.detection_count}</td>
                    <td>{it.processing_time_ms.toFixed(0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="pagination">
              <button className="btn" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Prev
              </button>
              <span>
                Page {page} of {totalPages} ({total} total)
              </span>
              <button className="btn" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
                Next
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
