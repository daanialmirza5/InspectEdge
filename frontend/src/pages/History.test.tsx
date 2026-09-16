import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../services/api";
import History from "./History";

vi.mock("../services/api");
const mockedApi = vi.mocked(api, true);

describe("History", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("shows an empty state when there are no inspections", async () => {
    mockedApi.listInspections.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 20 });
    mockedApi.reportsCsvUrl.mockReturnValue("/api/reports/inspections.csv");

    render(
      <MemoryRouter>
        <History />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/No inspections have been recorded yet/i)).toBeInTheDocument());
  });

  it("renders a table row for each returned inspection", async () => {
    mockedApi.listInspections.mockResolvedValue({
      items: [
        {
          id: "abc12345",
          created_at: new Date().toISOString(),
          source_type: "image",
          product_type: "widget",
          decision: "PASS",
          status: "completed",
          detection_count: 0,
          processing_time_ms: 120,
          model_is_demo: true,
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    });
    mockedApi.reportsCsvUrl.mockReturnValue("/api/reports/inspections.csv");

    render(
      <MemoryRouter>
        <History />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("abc12345")).toBeInTheDocument());
    expect(screen.getByText("PASS")).toBeInTheDocument();
    expect(screen.getByText("widget")).toBeInTheDocument();
  });
});
