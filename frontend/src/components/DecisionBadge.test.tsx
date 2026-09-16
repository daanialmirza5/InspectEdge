import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import DecisionBadge from "./DecisionBadge";

describe("DecisionBadge", () => {
  it("renders the decision text with the matching class", () => {
    render(<DecisionBadge decision="REJECT" />);
    const badge = screen.getByText("REJECT");
    expect(badge).toBeInTheDocument();
    expect(badge.className).toContain("badge-REJECT");
  });
});
