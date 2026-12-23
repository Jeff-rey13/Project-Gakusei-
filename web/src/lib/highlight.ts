const squash = (s: string) => s.toLowerCase().replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, "");

/**
 * Indexes of the text fragments that together contain the quote.
 *
 * pdf.js splits a page into fragments at arbitrary points, so we glue them into
 * one whitespace-free string, find the quote in it, and map that span back.
 */
export function quoteFragments(fragments: string[], quote: string): number[] {
  const target = squash(quote);
  if (!target) return [];
  const starts: number[] = [];
  let joined = "";
  for (const fragment of fragments) {
    starts.push(joined.length);
    joined += squash(fragment);
  }
  const at = joined.indexOf(target);
  if (at < 0) return [];
  const end = at + target.length;
  return fragments
    .map((fragment, i) => [i, starts[i], starts[i] + squash(fragment).length] as const)
    .filter(([, start, stop]) => stop > start && start < end && stop > at)
    .map(([i]) => i);
}
