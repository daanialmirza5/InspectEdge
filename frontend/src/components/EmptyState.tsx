import type { ReactNode } from "react";

export default function EmptyState({ icon = "○", title, children }: { icon?: string; title: string; children?: ReactNode }) {
  return (
    <div className="empty-state">
      <div className="icon">{icon}</div>
      <div style={{ fontWeight: 600, color: "var(--text)" }}>{title}</div>
      {children && <div style={{ marginTop: 6, fontSize: 13 }}>{children}</div>}
    </div>
  );
}
