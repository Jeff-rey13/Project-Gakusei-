# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-28

First public release.

### Added

- Upload PDF, DOCX and TXT files; page numbers are kept, scanned pages and unreadable images are flagged.
- Tables extracted as Markdown so rows and columns survive retrieval.
- Four retrieval methods over the same chunks: BM25, embeddings (`bge-small-en-v1.5`), hybrid via reciprocal rank fusion, and hybrid with a cross-encoder re-ranker.
- Answers that cite file, page and an exact quote; quotes are checked word for word in code and unverifiable citations are dropped and flagged.
- "Not found" when the best passage scores below a threshold calibrated on held-out questions.
- Counting questions ("how many times does X appear") answered by code over every page.
- Citation viewer that opens the PDF page with pdf.js and highlights the quote.
- "Show working" panel with the top passages from all four methods.
- Copy or download answers as Markdown with citations; citation numbers stay fixed per session.
- Document comparison driven by a real text diff; identical files report "No differences found."
- Per-file checkboxes to choose what to search.
- Benchmark on SQuAD v1.1, SQuAD v2 (unanswerable) and BEIR SciFact with results written to `results/` by `make bench`.
- Security: random 128-bit session cookies, magic-byte file checks, size and page limits, sandboxed parsing with a timeout, rate limits, strict CSP, 24-hour retention, and an attack test suite.
- `docker compose up` runs everything locally with Ollama, for private documents.
- Follow-up questions rewritten into standalone ones from the last three turns.
- Summary, author and title questions answered from each file's opening passages.
- Live demo at https://project-gakusei.vercel.app (frontend on Vercel, API on Render's free tier).

### Fixed

- The API ran out of memory on Render's 512 MB tier; models now run four items at a time with one thread.
- Grouped citation markers like [3, 4] are split, a quote repeated by overlapping chunks is cited once, and the citation list is sorted.

[Unreleased]: https://github.com/Jeff-rey13/Project-Gakusei-/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Jeff-rey13/Project-Gakusei-/releases/tag/v0.1.0
