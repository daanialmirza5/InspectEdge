export default function Spinner({ label }: { label?: string }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 8, color: "var(--text-dim)", fontSize: 13 }}>
      <span className="spinner" aria-hidden="true" />
      {label ?? "Loading…"}
    </span>
  );
}
