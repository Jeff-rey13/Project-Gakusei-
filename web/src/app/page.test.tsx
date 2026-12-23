import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DEMO_NOTICE } from "@/components/PrivacyPanel";
import Home from "./page";

vi.stubGlobal("fetch", vi.fn(async () => new Response("[]", { status: 200 })));

describe("Home", () => {
  it("shows the demo warning and where files go", () => {
    render(<Home />);
    expect(screen.getByText(DEMO_NOTICE)).toBeDefined();
    expect(screen.getByText("Where your files go")).toBeDefined();
  });
});
