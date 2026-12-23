import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Home, { DEMO_NOTICE } from "./page";

describe("Home", () => {
  it("shows the demo warning", () => {
    render(<Home />);
    expect(screen.getByText(DEMO_NOTICE)).toBeDefined();
  });
});
