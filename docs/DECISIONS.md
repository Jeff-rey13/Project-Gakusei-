# Design decisions

One short paragraph per choice: what was chosen, the alternative, and why.

## 1. One repo, Python at the root, Next.js in `web/`

Chosen: a single repository with the Python backend (`api/`, `engine/`, `bench/`) at the root and the frontend in `web/`. Alternative: two repositories, or a `backend/` + `frontend/` split. One repo lets a single Makefile and one CI job check everything together, and keeps Python imports short (`from engine.chunking import ...`). The retrieval code lives under `engine/retrieval/` so the engine stays free of HTTP code and the benchmark can import it directly.

## 2. Makefile as the only entry point, used by CI too

Chosen: CI runs `make install`, `make lint`, `make test`, `make audit` rather than repeating the commands in YAML. Alternative: separate CI steps per tool. Using the same commands locally and in CI means a green local run predicts a green CI run, and there is one place to change a command.

## 3. Exact version pins

Chosen: exact versions in `pyproject.toml` and `web/package.json`, plus `uv.lock` and `package-lock.json`, with Dependabot proposing upgrades weekly. Alternative: version ranges (`^`, `>=`). Exact pins make the benchmark reproducible and satisfy the security rule on pinned dependencies; Dependabot keeps them from going stale.

## 4. Next.js 16 instead of 15

Chosen: Next.js 16. Alternative: Next.js 15, which `create-next-app@15` generated. Next 15 bundles a `postcss` version with a high-severity advisory, so `make audit` failed on day one; the project has no code tied to 15, so moving to the current major was cheaper than overriding a transitive dependency.

## 5. MIT licence

Chosen: MIT. Alternative: Apache-2.0 or GPL. MIT is the shortest permissive licence, so anyone can self-host or reuse the code, and it is compatible with the MIT, BSD and Apache-2.0 dependencies the project allows. Apache-2.0 adds a patent grant that this project doesn't need; GPL would put off people who want to embed the engine.

## 6. pip-audit skips the project itself

Chosen: `pip-audit --skip-editable`. Alternative: auditing an exported requirements file. uv installs this project in editable mode, and pip-audit fails when it can't find `gakusei` on PyPI; skipping only editable installs keeps every real dependency audited with one short command.

## 7. File type from magic bytes, loaders take bytes

Chosen: `sniff()` reads the first bytes (`%PDF-`, a ZIP with `word/document.xml`, or NUL-free UTF-8) and ignores the file name; loaders take `bytes`, not paths. Alternative: trust the extension or the browser's MIME type. Both are set by the uploader, so a renamed `.exe` would get through. Taking bytes means the API never writes an upload to disk under a user-chosen name before it's checked.

## 8. DOCX page numbers from stored page breaks

Chosen: walk the DOCX XML in reading order and start a new page at explicit page breaks and Word's `lastRenderedPageBreak` markers. Alternative: convert to PDF with LibreOffice to get exact pages, or report everything as page 1. Conversion adds a 500 MB dependency and a slow subprocess; page 1 for everything makes citations useless. The stored markers match what the author last saw in Word, and when a file has none we honestly fall back to one page.

## 9. Tables become their own Markdown chunks; their text leaves the page text

Chosen: pdfplumber's line-based table finder, each table rendered as Markdown, and the page text re-extracted from outside the table boxes. Alternative: keep pypdf's flat text, which already contains the table words. Flat text loses which number belongs to which column, so "what was South's revenue?" retrieves a jumble; keeping both copies would make every table match twice and crowd out other passages. Boxes with one row or one column are dropped because they're usually borders around prose.

## 10. Chunks never cross pages and are sliced from the original text

Chosen: 200-word windows with 40 words of overlap, restarted on every page, cut out of the page string by character offsets. Alternative: one continuous stream across pages, or re-joining split words with single spaces. A chunk spanning two pages can't be cited to one page, and re-joined text differs from the source in whitespace, which would make the word-for-word quote check fail for reasons that have nothing to do with the model. The cost is a few short chunks at page ends, which retrieval handles fine.

## 11. Datasets pinned by SHA-256, samples drawn in code with seed 42

Chosen: `make data` downloads from the original URLs and refuses any file whose hash differs; question samples come from `random.Random(42)` at run time. Alternative: commit the datasets, or commit lists of sampled ids. Committing data bloats the repo and redistributes it; the hash check gives the same guarantee (identical inputs everywhere) and fails loudly if upstream ever changes. The whole dev set of paragraphs stays in the corpus, so retrieval has to find the gold paragraph among ~2,000, not among 500.

## 12. BM25 with bm25s, English stopwords and Snowball stemming

Chosen: `bm25s` with stemming, dropping zero-score documents from results. Alternative: `rank_bm25`, or Elasticsearch/OpenSearch. `rank_bm25` scores every document in pure Python per query, which is slow on 5,000 abstracts; a search server is a whole extra service for a demo. `bm25s` precomputes scores into a sparse matrix and queries in well under a millisecond. Zero-score documents share no words with the query, so returning them would only feed noise into rank fusion.

## 13. Exact dot-product search over normalised BGE vectors, CPU-only torch

Chosen: `bge-small-en-v1.5` with normalised vectors, brute-force matrix multiply plus `argpartition`, and the CPU build of PyTorch. Alternative: a vector database (FAISS, Chroma, pgvector) and GPU torch. A session holds at most 300 pages (a few thousand chunks), and even SciFact is 5,000 vectors of 384 numbers: an exact search is a few milliseconds and has no approximation error to explain away in the benchmark. CPU wheels keep the Docker image and free hosts viable; GPU would only speed up indexing.

## 14. Retrievers take an injectable encoder

Chosen: `DenseIndex` accepts any object with `encode(texts, is_query)`; the real BGE model loads lazily once per process. Alternative: load the model inside the index. Injection lets unit tests run in milliseconds with a toy encoder and no 130 MB download, while the API and benchmark share one loaded model.

## 15. Reciprocal rank fusion with k = 60, 50 candidates per method

Chosen: RRF over the top 50 of BM25 and of embeddings. Alternative: a weighted sum of normalised scores (for example 0.5 × BM25 + 0.5 × cosine). Score normalisation depends on the query (min-max over one result list) and needs a tuned weight that would overfit the benchmark; RRF has one constant, taken from the paper rather than tuned on our data, and only needs ranks. Searching 50 deep lets a passage that one method ranks low still surface when the other method ranks it high.

## 16. Cross-encoder re-ranks only hybrid's top 20

Chosen: `ms-marco-MiniLM-L-6-v2` scores the top 20 hybrid candidates. Alternative: re-rank everything, or use a larger re-ranker such as `bge-reranker-base`. A cross-encoder runs the full model once per (query, passage) pair, so cost grows with depth; 20 keeps a question to a few hundred milliseconds on CPU while the gold passage is almost always already in hybrid's top 20. The six-layer MiniLM is the smallest model trained on MS MARCO relevance and is Apache-2.0 licensed.

## 17. Two gates for honesty: a re-ranker threshold before the model, a quote check after

Chosen: skip the model entirely when the best cross-encoder score is below a calibrated threshold; after it answers, keep only citations whose quote appears word for word (whitespace and curly quotes aside) in the cited passage, and flag the answer if none survive. Alternative: trust the model to say "I don't know" and to quote correctly. Small models answer confidently from weak passages and paraphrase inside quotation marks; code checks are cheap, deterministic and testable. The cross-encoder's score is used because, unlike BM25 or RRF scores, it's an absolute relevance judgement comparable across questions.

## 18. Counting questions are answered by code

Chosen: "how many times does X appear" is answered by a whole-word, case-insensitive count over every page, with a per-page breakdown; other whole-document questions ("list every...") get an honest "needs the whole document" reply. Alternative: let the model count from the top passages. It only sees five passages, so any count it gives is a guess.

## 19. The benchmark chunks corpora like the app and scores documents, not chunks

Chosen: every corpus goes through the app's own 200/40 chunker; each method returns its top 20 chunks, which are mapped back to their documents (keeping each document's best rank) before recall and MRR are computed. Alternative: index whole SQuAD paragraphs and SciFact abstracts. Whole documents would measure a system we don't ship; chunk-level scoring would count a document twice when two of its chunks rank highly.

## 20. In-memory sessions behind a same-site proxy

Chosen: sessions, files, chunks and vectors live in the API process's memory, keyed by a random 128-bit id in an `HttpOnly`, `Secure`, `SameSite=Strict` cookie; the web app proxies `/api/*` to the backend so the browser only ever talks to one site. Alternative: a database plus object storage, and calling the backend's domain directly. A demo with 24-hour retention doesn't need persistence, and memory makes "delete after 24 hours" trivially true (a restart deletes everything). Calling another domain directly would make the cookie cross-site, which `SameSite=Strict` blocks; the proxy keeps the strict setting and makes CORS a second line of defence rather than the only one.

## 21. Parse uploads in a spawned child process

Chosen: every upload is parsed in a fresh `spawn` process with a 20-second timeout and, on Linux, a 1 GB address-space limit; the child sends back plain `Page` objects. Alternative: parse in a thread. A thread can't be killed when a crafted PDF makes the parser loop, and a memory blow-up would take the whole API down. Spawning costs under a second per file, which is fine for uploads.

## 22. Embeddings computed once per file; indexes built per question

Chosen: vectors are computed at upload and stored with the file; each question builds BM25 and stacks the stored vectors for just the selected files. Alternative: one index per session updated in place. Rebuilding BM25 over at most 300 pages takes milliseconds, and building per question makes the file checkboxes exact without any index bookkeeping.

## 23. Plain React state, no UI or data-fetching libraries

Chosen: a handful of client components with `useState`, a 60-line typed `fetch` wrapper, and Tailwind. Alternative: React Query, a component library (shadcn/ui, MUI) or a global store. The page has one list of files and a list of answers; libraries would add more code to explain than they remove. React escapes every string it renders, so as long as nothing uses `dangerouslySetInnerHTML`, document text can't become markup; a test checks that a `<script>` in an answer stays text.

## 24. Highlight by matching pdf.js text fragments, drawn over a canvas

Chosen: render the cited page to a canvas with pdf.js, glue the page's text fragments into one whitespace-free string, find the quote in it, and draw boxes over the fragments it spans. Alternative: pdf.js's full text layer with the browser's find, or a PDF viewer component. pdf.js splits text at arbitrary points (mid-word, mid-line), so searching fragment by fragment misses most quotes; a viewer component brings toolbars and its own CSP needs. The matching is a 20-line pure function with unit tests, and the PDF is fetched from the session's own endpoint, so it never leaves the visitor's session.

## 25. Self-hosting is one `docker compose up` with Ollama, models baked into the image

Chosen: a Compose file with four services (Ollama, a one-off model pull, the API, the web app), the API image carrying both small retrieval models, and the web port bound to 127.0.0.1 only. Alternative: ask self-hosters to install Python, Node and Ollama themselves. People who need privacy are often not developers; one command that keeps everything on the machine is the feature. Baking the models in makes the image bigger (about 1.5 GB) but means the app works offline after the first pull, and binding to localhost stops it being exposed on a shared network by accident.

## 26. Glass look from plain Tailwind, motion from the `motion` library

Chosen: three small CSS utilities (`glass`, `glass-strong`, `glass-inset`) built on `backdrop-filter`, and Motion (MIT) for the animations: answers sliding in, panels opening to their real height, the citation viewer rising from the bottom. Alternatives: a glass component kit, or SVG "liquid glass" refraction. Glass kits wrap the same few CSS lines in a dependency, and refraction filters only render properly in Chromium and stutter on phones. Only the large panels blur (smaller surfaces get tint only), the blur is lighter below 640 px, and the page falls back to solid panels and no movement when the device asks for reduced transparency or reduced motion.

## 27. A three-pane notebook layout: sources, chat, viewer

Chosen: sources on the left, the chat in the middle, and the cited page or the compare tool on the right, so a citation opens next to the answer that made it. On phones the three panes become tabs. Alternative: the single column with a pop-up citation viewer we had first. The pop-up covered the answer you were checking; side by side, reading an answer and checking its quote happen together, which is the whole point of the app. Page state moved into one `useNotebook` hook so the panes share it without prop chains.

## 28. Summary and file questions skip search instead of being refused

Chosen: questions about the session's files ("how many sources?") are answered in code from the file list, and summary questions ("what does my source say?") send the model the opening passages of each selected file, taking turns between files. Alternative: let them fall through to search, where no passage matches a vague question, the re-ranker scores everything low, and the not-found gate refuses. That refusal was technically honest but wrong for the user: the answer is in the documents, it just isn't in one passage. The quote check still runs on summaries, so they keep their citations, and "Show working" is empty because no search ran.

## 29. Owl navy and highlighter amber instead of purple glass

Chosen: solid surfaces with hairline borders, the owl's uniform navy for ink and actions, and one accent, the amber of its eyes, used only for evidence: citation markers and the highlighted quote on the page share it, so amber always means "this came from your document". Geist with Geist Mono for page numbers and scores, and dark mode that follows the device. Alternative: keep the glass panels and violet gradients. Those read as a generic AI product and gave colour no meaning; a single accent tied to one idea is easier to scan and says what the app is about. A pass against the Vercel web interface guidelines added visible keyboard focus, larger touch targets, a confirm step on "Delete my files" and a theme colour.

## 30. Glass, rebuilt on the owl palette with measured contrast

Chosen: frosted panels (24px blur, 30% tint) over soft navy, amber and teal shapes that drift at three depths with the pointer, a 1px rim and top highlight lit from above, muted navy rims in dark mode, and hover lifts on transform only. The first glass attempt looked flat because there was almost nothing behind the glass to blur. Text colours were set by computing WCAG contrast over the worst case (canvas, strongest shape and tint stacked), so every text colour stays at 4.5:1 or better in both modes. Panels turn solid when the browser can't blur or the device asks for less transparency, and the parallax and lifts stop under reduced motion. Alternative: stay with flat surfaces (decision 29), which was easier to keep legible but lost the depth the owner wanted.

## 31. ONNX Runtime for the deployed API, PyTorch for the benchmark

Chosen: the deployed image runs both models from their official ONNX exports with onnxruntime and the fast tokenizer, without PyTorch. Alternative: ship sentence-transformers on PyTorch everywhere, or pay for a bigger host. Why: Hugging Face now charges for Docker Spaces and Render's free tier has 512 MB; with PyTorch the API used 677 MB, with ONNX 397 MB. A parity check on 50 SQuAD questions gave the same top-1 and top-10 passages and re-ranker scores within 1e-5, so the benchmark (still run on PyTorch) describes what the live app does.

## 32. Follow-ups are rewritten into standalone questions

Chosen: the web app sends the last three turns with each question; a versioned prompt (`rewrite/v1`) has the model turn a follow-up like "what kind of financial regret?" into a short standalone question, and the API searches with both the original and the rewrite, letting the gate judge whichever found the better passage. Alternative: pass the whole chat to the answer model, or keep the app stateless. Why: the words a follow-up needs live in the previous answer, not in the question, so search alone can't find them; rewriting keeps retrieval, the gate and the quote check exactly as they were, and costs one extra model call only when there is history.

## 33. ONNX runs four items at a time

Chosen: the deployed models embed and re-rank four texts per call. Alternative: batches of 32, which is faster. Why: attention memory grows with batch size times tokens squared; on a 51-chunk book, batch 32 peaked at 630 MB and Render killed the process on the first real upload, while batch 4 peaked at 407 MB. It costs about a second per book and a quarter of a second per question, and the vectors and scores are the same.

## 34. The live demo is a preview; the full version runs locally

Chosen: keep the API on Render's free tier and say plainly in the README and in the app's error messages that the demo is slow, with `docker compose up` as the way to use the whole project. Alternative: pay for a Hugging Face Space with 2 vCPU and 16 GB, or cut the embedding model and re-ranker from the hosted version. Why: the free tier has 0.1 CPU, and on one core reading a short book takes about 17 seconds and a question about 6, so the demo can't be fast; cutting models would make the live app weaker than the benchmarked one, and the project's own rule is no card on any provider.

## 35. Paired bootstrap intervals before calling a method better

Chosen: every method-versus-method gap in the README comes with a 95% paired-bootstrap interval over the same questions, and a gap is called real only when the interval excludes zero. Alternative: compare averages, or run a significance test per pair. Why: several averages differ by a point or two, and on 300 to 500 questions that can be noise; resampling questions in pairs needs no assumptions about the score distribution and shows the size of the gap, not just a yes or no. It changed one conclusion: on SQuAD, hybrid fusion is not measurably better than BM25.

## 36. A personal project, not open source

Chosen: all rights reserved; anyone may read the code and run it locally to try it, but not copy or reuse it without permission. This replaces the MIT licence from decision 5. Alternative: keep MIT and only decline pull requests. Why: this is my own portfolio project and I want to keep control of how it's used; reading and running it is enough for anyone evaluating it.
