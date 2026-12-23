"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(title="Ask your documents", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check used by CI, the host and `make dev`."""
    return {"status": "ok"}
