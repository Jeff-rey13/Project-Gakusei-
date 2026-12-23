# Third-party models, datasets and software

Gakusei's own code is MIT licensed (see [LICENSE](LICENSE)). It uses the models,
datasets and libraries below, each under its own licence. Nothing in this table is
committed to the repository: models download on first use or are baked into the
Docker image, and datasets are fetched by `make data`.

## Models

| Model | Used for | Licence | Source |
|---|---|---|---|
| `BAAI/bge-small-en-v1.5` | Embedding retrieval | MIT | [Hugging Face](https://huggingface.co/BAAI/bge-small-en-v1.5) |
| `cross-encoder/ms-marco-MiniLM-L-6-v2` | Re-ranking | Apache-2.0 | [Hugging Face](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2) |
| `qwen3:4b` (via Ollama) | Answers in the benchmark and self-hosted mode | Apache-2.0 | [Ollama library](https://ollama.com/library/qwen3) |
| `qwen/qwen3.8-27b` (via Groq) | Answers in the public demo; called as a hosted API, never redistributed | See the model card and [Groq's terms](https://groq.com/terms-of-use) | [Groq models](https://console.groq.com/docs/models) |

## Datasets (benchmark only)

| Dataset | Licence | Source | Note |
|---|---|---|---|
| SQuAD v1.1 dev | CC BY-SA 4.0 | [rajpurkar.github.io/SQuAD-explorer](https://rajpurkar.github.io/SQuAD-explorer/) | |
| SQuAD v2.0 dev | CC BY-SA 4.0 | [rajpurkar.github.io/SQuAD-explorer](https://rajpurkar.github.io/SQuAD-explorer/) | |
| BEIR SciFact | CC BY-NC 2.0 | [BEIR](https://github.com/beir-cellar/beir), [SciFact](https://github.com/allenai/scifact) | **Non-commercial.** Downloaded for evaluation only, never redistributed. Don't use it to train or ship a commercial product. |

## Software (direct dependencies)

Versions are pinned in `pyproject.toml`, `uv.lock`, `web/package.json` and `web/package-lock.json`.

| Package | Licence |
|---|---|
| FastAPI, Pydantic, pdfplumber, pdfminer.six, python-docx, PyYAML, bm25s, PyStemmer | MIT (PyStemmer also BSD) |
| uvicorn, httpx2, pypdf | BSD-3-Clause |
| python-multipart, sentence-transformers, transformers, huggingface-hub | Apache-2.0 |
| PyTorch | BSD-3-Clause and other permissive licences |
| NumPy | BSD-3-Clause and other permissive licences |
| pypdfium2 | BSD-3-Clause / Apache-2.0 (bundles PDFium) |
| Pillow | MIT-CMU |
| Next.js, React, Tailwind CSS | MIT |
| pdf.js (`pdfjs-dist`) | Apache-2.0 |
| Motion (`motion`) | MIT |
| Lucide icons (`lucide-react`) | ISC |
| Geist and Geist Mono fonts (via `next/font`, self-hosted) | SIL Open Font License 1.1 |
| sharp (installed by Next.js for image optimisation) | Apache-2.0; its prebuilt binaries bundle libvips, which is **LGPL-3.0**, dynamically linked |

No GPL dependency is used. The only copyleft component is libvips inside sharp's
prebuilt binary, which Next.js loads as a separate library; that doesn't affect the
licence of Gakusei's code.

## Artwork

The Gakusei owl mascot (`web/public/gakusei-owl.svg`) belongs to the project owner.
