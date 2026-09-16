import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../services/api";
import Settings from "./Settings";

vi.mock("../services/api");
const mockedApi = vi.mocked(api, true);

const baseSettings = {
  confidence_threshold: 0.4,
  iou_threshold: 0.45,
  image_size: 640,
  reject_classes: [] as string[],
  review_classes: [] as string[],
  reject_min_confidence: 0.6,
  product_type_default: "generic",
  max_upload_size_mb: 15,
  data_retention_days: 0,
};

describe("Settings", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mockedApi.modelStatus.mockResolvedValue({
      installed: true,
      is_demo: true,
      name: "Demo COCO Object Detector",
      filename: "yolov8n.pt",
      path: "/models/yolov8n.pt",
      format: "pt",
      task: "detect",
      version: "pretrained-coco",
      device: "cpu",
      backend: "ultralytics",
      loaded: true,
      error: null,
      class_names: [],
    });
  });

  it("loads current settings and saves an update", async () => {
    mockedApi.getSettings.mockResolvedValue(baseSettings);
    mockedApi.updateSettings.mockResolvedValue({ ...baseSettings, confidence_threshold: 0.55 });

    render(<Settings />);

    await waitFor(() => expect(screen.getByText(/Save Settings/i)).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: /Save Settings/i }));

    await waitFor(() => expect(mockedApi.updateSettings).toHaveBeenCalledWith(baseSettings));
    await waitFor(() => expect(screen.getByText("Saved.")).toBeInTheDocument());
  });

  it("shows an error if loading settings fails", async () => {
    mockedApi.getSettings.mockRejectedValue(new Error("boom"));
    render(<Settings />);
    await waitFor(() => expect(screen.getByText("boom")).toBeInTheDocument());
  });
});
