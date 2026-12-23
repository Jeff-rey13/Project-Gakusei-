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

Chosen: `pip-audit --skip-editable`. Alternative: auditing an exported requirements file. uv installs this project in editable mode, and pip-audit fails when it can't find `ask-your-documents` on PyPI; skipping only editable installs keeps every real dependency audited with one short command.
