# API image, for Render, Hugging Face Spaces or docker compose. Hosts set PORT.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv
# ONNX Runtime instead of PyTorch keeps the API under 512 MB (see models.py).
# One model thread and two malloc arenas suit a free 0.1 CPU host; compose raises them.
ENV MODEL_BACKEND=onnx \
    ONNX_THREADS=1 \
    MALLOC_ARENA_MAX=2 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_SYNC=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface \
    PATH="/app/.venv/bin:$PATH"

RUN useradd --create-home --uid 1000 app
WORKDIR /app
RUN chown app /app
USER app

# Dependencies first, so code changes don't reinstall them. No dev or torch groups.
COPY --chown=app pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-default-groups --no-install-project
COPY --chown=app api ./api
COPY --chown=app engine ./engine
COPY --chown=app bench ./bench
RUN uv sync --frozen --no-default-groups

# Bake both models into the image: no downloads at runtime, and cold starts stay short.
RUN python -c "from engine.retrieval.models import embedder, reranker; embedder(); reranker()"

ENV PORT=7860
EXPOSE 7860
HEALTHCHECK CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/health')"
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers"]
