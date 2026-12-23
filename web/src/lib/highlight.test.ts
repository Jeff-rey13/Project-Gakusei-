import { describe, expect, it } from "vitest";
import { quoteFragments } from "./highlight";

describe("quoteFragments", () => {
  const fragments = ["The library ", "opens at 9 a.m.", " on week", "days and closes", " at 6 p.m."];

  it("finds a quote split across fragments", () => {
    expect(quoteFragments(fragments, "opens at 9 a.m. on weekdays")).toEqual([1, 2, 3]);
  });

  it("ignores case, spacing and curly quotes", () => {
    expect(quoteFragments(["It’s   CLOSED"], "it's closed")).toEqual([0]);
  });

  it("returns nothing when the quote isn't on the page", () => {
    expect(quoteFragments(fragments, "open on sundays")).toEqual([]);
    expect(quoteFragments(fragments, "   ")).toEqual([]);
  });
});
