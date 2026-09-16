import type {
  AnalyticsDefects,
  AnalyticsSummary,
  AnalyticsTrends,
  CameraStatusOut,
  HealthOut,
  InspectionListResponse,
  InspectionOut,
  ModelStatusOut,
  SettingsOut,
  SettingsUpdate,
} from "../types/api";

const BASE = "/api";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function handle<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    let message = `Request failed (${resp.status})`;
    try {
      const body = await resp.json();
      if (body?.detail) message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // ignore parse failure, use default message
    }
    throw new ApiError(resp.status, message);
  }
  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

export const api = {
  health: () => fetch(`${BASE}/health`).then((r) => handle<HealthOut>(r)),

  modelStatus: () => fetch(`${BASE}/model/status`).then((r) => handle<ModelStatusOut>(r)),
  modelReload: () => fetch(`${BASE}/model/reload`, { method: "POST" }).then((r) => handle<ModelStatusOut>(r)),
  cameraStatus: (index = 0) => fetch(`${BASE}/model/camera/status?index=${index}`).then((r) => handle<CameraStatusOut>(r)),

  getSettings: () => fetch(`${BASE}/settings`).then((r) => handle<SettingsOut>(r)),
  updateSettings: (update: SettingsUpdate) =>
    fetch(`${BASE}/settings`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(update),
    }).then((r) => handle<SettingsOut>(r)),

  inspectImage: (file: File, productType: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("product_type", productType);
    return fetch(`${BASE}/inspect/image`, { method: "POST", body: form }).then((r) => handle<InspectionOut>(r));
  },

  inspectVideo: (file: File, productType: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("product_type", productType);
    return fetch(`${BASE}/inspect/video`, { method: "POST", body: form }).then((r) => handle<InspectionOut>(r));
  },

  inspectCamera: (cameraIndex: number, productType: string) => {
    const form = new FormData();
    form.append("camera_index", String(cameraIndex));
    form.append("product_type", productType);
    return fetch(`${BASE}/inspect/camera`, { method: "POST", body: form }).then((r) => handle<InspectionOut>(r));
  },

  listInspections: (params: Record<string, string | number | undefined>) => {
    const usp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") usp.set(k, String(v));
    });
    return fetch(`${BASE}/inspections?${usp.toString()}`).then((r) => handle<InspectionListResponse>(r));
  },
  getInspection: (id: string) => fetch(`${BASE}/inspections/${id}`).then((r) => handle<InspectionOut>(r)),
  updateNotes: (id: string, notes: string) =>
    fetch(`${BASE}/inspections/${id}/notes`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes }),
    }).then((r) => handle<InspectionOut>(r)),
  deleteInspection: (id: string) => fetch(`${BASE}/inspections/${id}`, { method: "DELETE" }).then((r) => handle<void>(r)),

  analyticsSummary: () => fetch(`${BASE}/analytics/summary`).then((r) => handle<AnalyticsSummary>(r)),
  analyticsDefects: () => fetch(`${BASE}/analytics/defects`).then((r) => handle<AnalyticsDefects>(r)),
  analyticsTrends: (days = 30) => fetch(`${BASE}/analytics/trends?days=${days}`).then((r) => handle<AnalyticsTrends>(r)),

  reportsCsvUrl: () => `${BASE}/reports/inspections.csv`,
  reportUrl: (id: string) => `${BASE}/reports/inspections/${id}`,
};
