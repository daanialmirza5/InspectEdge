import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../services/api";
import type { HealthOut, ModelStatusOut } from "../types/api";

const links = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/inspect", label: "New Inspection" },
  { to: "/history", label: "History" },
  { to: "/analytics", label: "Analytics" },
  { to: "/settings", label: "Settings" },
];

export default function Layout() {
  const [health, setHealth] = useState<HealthOut | null>(null);
  const [model, setModel] = useState<ModelStatusOut | null>(null);

  useEffect(() => {
    const load = () => {
      api.health().then(setHealth).catch(() => setHealth(null));
      api.modelStatus().then(setModel).catch(() => setModel(null));
    };
    load();
    const interval = setInterval(load, 15000);
    return () => clearInterval(interval);
  }, []);

  const backendOk = health?.status === "ok";
  const modelDot = !model ? "" : model.loaded ? (model.is_demo ? "warn" : "ok") : "bad";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-name">InspectEdge</div>
          <div className="brand-tagline">AI Defect Detection &amp; QC</div>
        </div>
        <nav>
          {links.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => "nav-link" + (isActive ? " active" : "")}>
              {l.label}
            </NavLink>
          ))}
        </nav>
        <div style={{ marginTop: "auto", padding: "14px 20px", display: "flex", flexDirection: "column", gap: 8 }}>
          <span className="status-pill">
            <span className={"dot " + (backendOk ? "ok" : "bad")} />
            Backend {backendOk ? "online" : "offline"}
          </span>
          <span className="status-pill">
            <span className={"dot " + modelDot} />
            Model {model ? (model.loaded ? (model.is_demo ? "demo" : "active") : "unavailable") : "…"}
          </span>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
