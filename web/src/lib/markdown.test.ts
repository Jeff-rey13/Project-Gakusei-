import { describe, expect, it } from "vitest";
import type { Answer } from "./api";
import { answerToMarkdown, splitCitations } from "./markdown";

const answer: Answer = {
  status: "answered",
  text: "Owls hunt at night [3].",
  citations: [{ number: 3, file_id: "f", file_name: "owls.pdf", page: 2, quote: "The owl hunts at night." }],
  working: {},
  used_method: "rerank",
  cached: false,
  searched_for: null,
};

describe("answerToMarkdown", () => {
  it("keeps citation numbers and lists sources", () => {
    expect(answerToMarkdown("When do owls hunt?", answer)).toBe(
      '**Q:** When do owls hunt?\n\nOwls hunt at night [3].\n\n**Sources**\n\n[3] owls.pdf, page 2: "The owl hunts at night."\n',
    );
  });

  it("flags unverified answers", () => {
    expect(answerToMarkdown("q", { ...answer, status: "unverified", citations: [] })).toContain("could not be verified");
  });
});

describe("splitCitations", () => {
  it("separates markers from text", () => {
    expect(splitCitations("A [1] and B [12].")).toEqual(["A ", 1, " and B ", 12, "."]);
  });
});
