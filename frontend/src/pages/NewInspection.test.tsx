import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../services/api";
import NewInspection from "./NewInspection";

vi.mock("../services/api");
const mockedApi = vi.mocked(api, true);

function makeFile(name = "part.jpg", type = "image/jpeg") {
  return new File(["fake-bytes"], name, { type });
}

describe("NewInspection - image tab", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("disables Run Inspection until a file is chosen", () => {
    render(
      <MemoryRouter>
        <NewInspection />
      </MemoryRouter>
    );
    expect(screen.getByRole("button", { name: /Run Inspection/i })).toBeDisabled();
  });

  it("shows an error message when the inspection request fails", async () => {
    mockedApi.inspectImage.mockRejectedValue(new Error("request failed"));

    render(
      <MemoryRouter>
        <NewInspection />
      </MemoryRouter>
    );

    const input = document.getElementById("image-input") as HTMLInputElement;
    fireEvent.change(input, { target: { files: [makeFile()] } });

    const button = await screen.findByRole("button", { name: /Run Inspection/i });
    expect(button).not.toBeDisabled();
    fireEvent.click(button);

    await waitFor(() => expect(screen.getByText(/Inspection failed/i)).toBeInTheDocument());
  });
});
