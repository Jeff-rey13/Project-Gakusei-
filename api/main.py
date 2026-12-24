"""HTTP API: upload, ask, compare and delete, scoped to a cookie session."""

import logging
import os
import re
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any, Literal

import numpy as np
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api.limits import SlidingWindow
from api.parsing import ParseError, parse_in_subprocess
from api.sessions import MAX_FILE_BYTES, MAX_FILES, MAX_PAGES, Session, SessionStore, StoredFile
from engine.answer import NOT_FOUND, Answer, answer, is_answerable
from engine.chunking import Chunk, chunk_pages
from engine.compare import diff, document_lines, explain
from engine.followup import Turn, standalone
from engine.fulltext import NEEDS_WHOLE_DOCUMENT, count_term, needs_whole_document
from engine.llm import LLM, LLMError
from engine.loaders import FileKind, Page, page_warnings, sniff
from engine.overview import inventory, is_inventory, is_overview, opening_chunks
from engine.prompts import load_prompt
from engine.retrieval import Hit
from engine.retrieval.dense import DenseIndex
from engine.retrieval.methods import RetrievalMethods
from engine.retrieval.models import Encoder, Scorer, embedder, reranker

# Logs hold counts and errors only: never file names, document text or questions.
log = logging.getLogger("gakusei")

COOKIE = "sid"
TOP_K = 5
SHOWN_PER_METHOD = 3
QUESTIONS_PER_HOUR = 20
ANSWER_PROMPT = load_prompt("answer", 2)
REWRITE_PROMPT = load_prompt("rewrite", 1)


@dataclass
class Services:
    """Everything the API needs from the outside world; tests swap in fakes."""

    encoder: Callable[[], Encoder] = embedder
    scorer: Callable[[], Scorer] = reranker
    llm: Callable[[], LLM] = LLM.from_env
    parse: Callable[[bytes], list[Page]] = parse_in_subprocess
    store: SessionStore = field(default_factory=SessionStore)
    per_session: SlidingWindow = field(
        default_factory=lambda: SlidingWindow(QUESTIONS_PER_HOUR, 3600)
    )
    per_ip: SlidingWindow = field(default_factory=lambda: SlidingWindow(QUESTIONS_PER_HOUR, 3600))
    daily: SlidingWindow = field(
        default_factory=lambda: SlidingWindow(
            int(os.environ.get("DAILY_QUESTION_CAP", "1000")), 86400
        )
    )
    secure_cookie: bool = True
    trust_proxy: bool = field(default_factory=lambda: os.environ.get("TRUST_PROXY") == "1")


# ---------- response shapes ----------


class FileOut(BaseModel):
    id: str
    name: str
    kind: FileKind
    pages: int
    warnings: list[str]


class CitationOut(BaseModel):
    number: int
    file_id: str
    file_name: str
    page: int
    quote: str


class PassageOut(BaseModel):
    chunk_id: str
    file_name: str
    page: int
    text: str
    score: float


class TurnIn(BaseModel):
    question: str = Field(max_length=500)
    answer: str = Field(max_length=4000)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    file_ids: list[str] | None = None
    # Earlier turns, oldest first, so follow-ups like "explain that" can be searched.
    history: list[TurnIn] = Field(default=[], max_length=10)


class AskOut(BaseModel):
    status: Literal[
        "answered", "unverified", "not_found", "error", "counted", "needs_whole_document"
    ]
    text: str
    citations: list[CitationOut] = []
    working: dict[str, list[PassageOut]] = {}
    used_method: str | None = None
    cached: bool = False
    # What was searched for when a follow-up was rewritten; None when it was the question itself.
    searched_for: str | None = None


class CompareIn(BaseModel):
    file_a: str
    file_b: str


class ChangeOut(BaseModel):
    kind: str
    before: str
    after: str


class CompareOut(BaseModel):
    identical: bool
    changes: list[ChangeOut]
    explanation: str | None


# ---------- app ----------


def create_app(services: Services | None = None) -> FastAPI:
    svc = services or Services(secure_cookie=os.environ.get("INSECURE_COOKIE") != "1")
    app = FastAPI(title="Gakusei", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)

    origin = os.environ.get("FRONTEND_ORIGIN")
    if origin:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[origin],
            allow_credentials=True,
            allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Content-Type"],
        )

    @app.middleware("http")
    async def security_headers(request: Request, call_next: Callable[[Request], Any]) -> Response:
        response: Response = await call_next(request)
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    def session(request: Request, response: Response) -> Session:
        found = svc.store.get(request.cookies.get(COOKIE))
        if found:
            return found
        created = svc.store.create()
        response.set_cookie(
            COOKIE,
            created.id,
            max_age=int(svc.store.ttl),
            httponly=True,
            secure=svc.secure_cookie,
            samesite="strict",
            path="/",
        )
        return created

    CurrentSession = Annotated[Session, Depends(session)]

    def client_ip(request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if svc.trust_proxy and forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def own_file(s: Session, file_id: str) -> StoredFile:
        if file_id not in s.files:
            raise HTTPException(404, "File not found.")
        return s.files[file_id]

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/files")
    def list_files(s: CurrentSession) -> list[FileOut]:
        return [_file_out(f) for f in s.files.values()]

    @app.post("/api/files", status_code=201)
    async def upload(s: CurrentSession, file: Annotated[UploadFile, File()]) -> FileOut:
        if len(s.files) >= MAX_FILES:
            raise HTTPException(400, f"You can upload up to {MAX_FILES} files.")
        data = await file.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise HTTPException(413, f"Files must be under {MAX_FILE_BYTES // (1024 * 1024)} MB.")
        try:
            kind = sniff(data)  # cheap check before spawning a parser
            pages = svc.parse(data)
        except (ValueError, ParseError) as exc:
            log.info("upload rejected")
            raise HTTPException(415, str(exc)) from exc
        if s.pages_used + len(pages) > MAX_PAGES:
            raise HTTPException(400, f"A session can hold up to {MAX_PAGES} pages.")

        file_id = str(uuid.uuid4())
        name = _display_name(file.filename)
        chunks = chunk_pages(pages, file_id, name)
        vectors = (
            svc.encoder().encode([c.text for c in chunks], is_query=False)
            if chunks
            else np.empty((0, 0), dtype=np.float32)
        )
        stored = StoredFile(file_id, name, kind, data, pages, chunks, vectors, page_warnings(pages))
        s.files[file_id] = stored
        log.info("upload ok: %d pages, %d chunks", len(pages), len(chunks))
        return _file_out(stored)

    @app.get("/api/files/{file_id}/content")
    def content(s: CurrentSession, file_id: str) -> Response:
        stored = own_file(s, file_id)
        if stored.kind is not FileKind.PDF:
            raise HTTPException(404, "Only PDFs can be viewed.")
        # Served as an opaque PDF download, never rendered as HTML.
        return Response(
            stored.data,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=document.pdf"},
        )

    @app.delete("/api/files", status_code=204)
    def delete_all(s: CurrentSession) -> None:
        s.forget_files(list(s.files))
        s.citation_numbers.clear()

    @app.delete("/api/files/{file_id}", status_code=204)
    def delete_one(s: CurrentSession, file_id: str) -> None:
        own_file(s, file_id)
        s.forget_files([file_id])

    @app.post("/api/ask")
    def ask(s: CurrentSession, body: AskIn, request: Request) -> AskOut:
        if not (
            svc.per_session.allow(s.id)
            and svc.per_ip.allow(client_ip(request))
            and svc.daily.allow("all")
        ):
            raise HTTPException(429, f"You can ask up to {QUESTIONS_PER_HOUR} questions an hour.")
        files = [s.files[i] for i in (body.file_ids or s.files) if i in s.files]
        if not files:
            raise HTTPException(400, "Upload and select at least one file first.")
        question = body.question.strip()

        def respond(
            passages: list[Chunk], working: dict[str, list[PassageOut]], method: str | None
        ) -> AskOut:
            llm = svc.llm()
            key = (query.lower(), tuple(c.id for c in passages), ANSWER_PROMPT.id, llm.name)
            cached = key in s.answers
            if not cached:
                try:
                    s.answers[key] = answer(query, passages, llm, ANSWER_PROMPT)
                except LLMError as exc:
                    log.warning("answer model error: %s", type(exc).__name__)
                    raise HTTPException(503, "The answer model is unavailable right now.") from exc
            result: Answer = s.answers[key]
            by_id = {c.id: c for c in passages}
            citations = [_citation(s, by_id[c.chunk_id], c.quote) for c in result.citations]
            listed = sorted(citations, key=lambda c: c.number)
            return AskOut(
                status=result.status,
                text=_renumber(result.text, citations),
                citations=listed,
                working=working,
                used_method=method,
                cached=cached,
                searched_for=query if query != question else None,
            )

        if is_inventory(question):
            return AskOut(status="counted", text=inventory([(f.name, len(f.pages)) for f in files]))

        query = question
        if body.history:
            turns = [Turn(t.question, t.answer) for t in body.history]
            try:
                query = standalone(question, turns, svc.llm(), REWRITE_PROMPT)
            except LLMError as exc:
                log.warning("rewrite model error: %s", type(exc).__name__)

        if is_overview(query):
            opening = opening_chunks([f.chunks for f in files])
            if not opening:
                return AskOut(status="not_found", text="The selected files have no readable text.")
            return respond(opening, {}, None)

        if needs_whole_document(query):
            counted = count_term(query, [(f.name, p) for f in files for p in f.pages])
            if counted:
                return AskOut(status="counted", text=counted.summary())
            return AskOut(status="needs_whole_document", text=NEEDS_WHOLE_DOCUMENT)

        chunks = {c.id: c for f in files for c in f.chunks}
        if not chunks:
            return AskOut(status="not_found", text="The selected files have no readable text.")
        methods = _methods(files, svc)
        # Search with the user's words and the rewrite; the gate judges whichever found more.
        runs = [methods.search_all(q, TOP_K) for q in dict.fromkeys((question, query))]
        working = max(runs, key=lambda w: w["rerank"][0].score if w["rerank"] else float("-inf"))
        top = working["rerank"]
        shown: dict[str, list[PassageOut]] = {
            m: [_passage(chunks[h.id], h) for h in hits[:SHOWN_PER_METHOD]]
            for m, hits in working.items()
        }

        if not is_answerable(top[0].score if top else None):
            return AskOut(status="not_found", text=NOT_FOUND, working=shown, used_method="rerank")

        return respond([chunks[h.id] for h in top], shown, "rerank")

    @app.post("/api/compare")
    def compare(s: CurrentSession, body: CompareIn) -> CompareOut:
        a, b = own_file(s, body.file_a), own_file(s, body.file_b)
        changes = diff(document_lines(a.pages), document_lines(b.pages))
        explanation = None
        try:
            explanation = explain(changes, a.name, b.name, svc.llm())
        except LLMError:
            log.warning("compare explanation unavailable")
        return CompareOut(
            identical=not changes,
            changes=[ChangeOut(kind=c.kind, before=c.before, after=c.after) for c in changes],
            explanation=explanation,
        )

    return app


# ---------- helpers ----------


def _methods(files: Sequence[StoredFile], svc: Services) -> RetrievalMethods:
    chunks = [c for f in files for c in f.chunks]
    vectors = np.vstack([f.vectors for f in files if len(f.chunks)])
    ids, texts = [c.id for c in chunks], [c.text for c in chunks]
    encoder = svc.encoder()
    dense = DenseIndex.from_vectors(ids, vectors, encoder)
    return RetrievalMethods.build(ids, texts, encoder, svc.scorer(), dense=dense)


def _display_name(filename: str | None) -> str:
    # Display text only: strip any path and control characters, cap the length.
    name = re.split(r"[\\/]", filename or "")[-1]
    name = "".join(ch for ch in name if ch.isprintable()).strip()
    return name[:120] or "untitled"


def _file_out(f: StoredFile) -> FileOut:
    return FileOut(id=f.id, name=f.name, kind=f.kind, pages=len(f.pages), warnings=f.warnings)


def _passage(chunk: Chunk, hit: Hit) -> PassageOut:
    return PassageOut(
        chunk_id=chunk.id,
        file_name=chunk.file_name,
        page=chunk.page,
        text=chunk.text,
        score=round(hit.score, 4),
    )


def _citation(s: Session, chunk: Chunk, quote: str) -> CitationOut:
    return CitationOut(
        number=s.citation_number(chunk.id),
        file_id=chunk.file_id,
        file_name=chunk.file_name,
        page=chunk.page,
        quote=quote,
    )


def _renumber(text: str, citations: list[CitationOut]) -> str:
    """Swap the answer's [1], [2]... for the session-wide citation numbers."""
    numbers = {i: c.number for i, c in enumerate(citations, start=1)}
    return re.sub(r"\[(\d+)\]", lambda m: f"[{numbers.get(int(m[1]), m[1])}]", text)


app = create_app()
