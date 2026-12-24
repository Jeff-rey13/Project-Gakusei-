import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Answer } from "@/lib/api";
import { AnswerCard } from "./AnswerCard";

const answer: Answer = {
  status: "answered",
  text: "It says <script>alert(1)</script> at night [2].",
  citations: [{ number: 2, file_id: "f", file_name: "owls.pdf", page: 4, quote: "hunts at night" }],
  working: { rerank: [{ chunk_id: "c", file_name: "owls.pdf", page: 4, text: "<b>bold?</b>", score: 3.2 }] },
  used_method: "rerank",
  cached: false,
  searched_for: null,
};

describe("AnswerCard", () => {
  it("renders document text as text, never as markup", () => {
    const { container } = render(<AnswerCard question="q" answer={answer} onOpenCitation={() => {}} />);
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("b")).toBeNull();
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeDefined();
  });

  it("opens a citation when its marker is clicked", () => {
    const open = vi.fn();
    render(<AnswerCard question="q" answer={answer} onOpenCitation={open} />);
    fireEvent.click(screen.getByRole("button", { name: "[2]" }));
    expect(open).toHaveBeenCalledWith(answer.citations[0]);
  });

  it("shows retrieved passages as text when working is expanded", () => {
    const { container } = render(<AnswerCard question="q" answer={answer} onOpenCitation={() => {}} />);
    const toggle = screen.getByRole("button", { name: /Show working/ });
    fireEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    expect(screen.getByText("<b>bold?</b>")).toBeDefined();
    expect(container.querySelector("b")).toBeNull();
  });
});
