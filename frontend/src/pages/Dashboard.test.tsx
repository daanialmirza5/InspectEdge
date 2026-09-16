import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../services/api";
import Dashboard from "./Dashboard";

vi.mock("../services/api");

const mockedApi = vi.mocked(api, true);

describe("Dashboard", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("shows a loading state, then renders empty-state stats when there is no data", async () => {
    mockedApi.analyticsSummary.mockResolvedValue({
      total_inspections: 0,
      pass_count: 0,
      review_count: 0,
      reject_count: 0,
      error_count: 0,
      total_detections: 0,
      defect_rate: 0,
      avg_processing_time_ms: 0,
      model_installed: false,
    });
    mockedApi.analyticsDefects.mockResolvedValue({ by_class: [] });
    mockedApi.listInspections.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 5 });
    mockedApi.modelStatus.mockResolvedValue({
      installed: false,
      is_demo: false,
      name: null,
      filename: null,
      path: null,
      format: null,
      task: null,
      version: null,
      device: "cpu",
      backend: "ultralytics",
      loaded: false,
      error: "No model found.",
      class_names: [],
    });
    mockedApi.health.mockResolvedValue({ status: "ok", database: "ok", timestamp: "now", version: "0.1.0" });

    render(
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    );

    expect(screen.getByText(/Loading dashboard/i)).toBeInTheDocument();

    await waitFor(() => expect(screen.getByText("Total Inspections")).toBeInTheDocument());
    expect(screen.getByText(/No inference model is installed/i)).toBeInTheDocument();
    expect(screen.getByText(/No inspections yet/i)).toBeInTheDocument();
  });

  it("shows an error message when the API call fails", async () => {
    mockedApi.analyticsSummary.mockRejectedValue(new Error("network down"));
    mockedApi.analyticsDefects.mockResolvedValue({ by_class: [] });
    mockedApi.listInspections.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 5 });
    mockedApi.modelStatus.mockResolvedValue({
      installed: false,
      is_demo: false,
      name: null,
      filename: null,
      path: null,
      format: null,
      task: null,
      version: null,
      device: "cpu",
      backend: "ultralytics",
      loaded: false,
      error: null,
      class_names: [],
    });
    mockedApi.health.mockResolvedValue({ status: "ok", database: "ok", timestamp: "now", version: "0.1.0" });

    render(
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/Failed to load dashboard/i)).toBeInTheDocument());
  });
});
