"""Model names and lazy, process-wide loading (each model loads once, on first use).

Two runtimes for the same weights. The benchmark uses sentence-transformers on
PyTorch; the deployed API uses each model's official ONNX export, because
PyTorch alone needs more memory than a free 512 MB host has. MODEL_BACKEND
picks one; without it we use PyTorch when it's installed.
"""

import os
from functools import cache
from importlib.util import find_spec
from typing import Any, Protocol

import numpy as np
from numpy.typing import NDArray

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
# BGE was trained with this instruction on queries only, never on passages.
_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


_MAX_TOKENS = 512
_ONNX_BATCH = 4


def _backend() -> str:
    default = "torch" if find_spec("sentence_transformers") else "onnx"
    return os.environ.get("MODEL_BACKEND", default)


class _OnnxModel:
    """A Hub model's ONNX export and its fast tokenizer, without PyTorch."""

    def __init__(self, repo: str) -> None:
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_file(hf_hub_download(repo, "tokenizer.json"))
        self._tokenizer.enable_truncation(_MAX_TOKENS)
        self._tokenizer.enable_padding()
        options = ort.SessionOptions()
        # The arena keeps every peak allocation; on a 512 MB box we'd rather give it back.
        options.enable_cpu_mem_arena = False
        # ONNX Runtime sizes its pool from the host's cores, not the container's CPU
        # share; on a 0.1 CPU host dozens of threads only fight. 0 lets it decide.
        options.intra_op_num_threads = int(os.environ.get("ONNX_THREADS", "0"))
        self._session = ort.InferenceSession(
            hf_hub_download(repo, "onnx/model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self._inputs = {i.name for i in self._session.get_inputs()}

    def first(self, items: list[Any]) -> NDArray[np.float32]:
        """Position 0 of the first output per item: BGE's [CLS] vector, the cross-encoder's logit.

        Runs a few items at a time. Attention memory grows with batch x tokens², so
        32 full chunks at once is a few hundred MB, enough to get the process killed
        on a 512 MB host.
        """
        step = _ONNX_BATCH
        return np.concatenate(
            [self._run(items[i : i + step])[:, 0] for i in range(0, len(items), step)]
        )

    def _run(self, batch: list[Any]) -> NDArray[np.float32]:
        encoded = self._tokenizer.encode_batch(batch)
        feed = {
            "input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encoded], dtype=np.int64),
            "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64),
        }
        out = self._session.run(None, {k: v for k, v in feed.items() if k in self._inputs})
        return np.asarray(out[0], dtype=np.float32)


class Encoder(Protocol):
    def encode(self, texts: list[str], *, is_query: bool) -> NDArray[np.float32]:
        """Unit-length vectors, one row per text."""
        ...


class BgeEncoder:
    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(EMBED_MODEL, device="cpu")

    def encode(self, texts: list[str], *, is_query: bool) -> NDArray[np.float32]:
        if is_query:
            texts = [_QUERY_PREFIX + t for t in texts]
        vectors = self._model.encode(texts, batch_size=64, normalize_embeddings=True)
        return np.asarray(vectors, dtype=np.float32)


class OnnxBgeEncoder:
    def __init__(self) -> None:
        self._model = _OnnxModel(EMBED_MODEL)

    def encode(self, texts: list[str], *, is_query: bool) -> NDArray[np.float32]:
        if is_query:
            texts = [_QUERY_PREFIX + t for t in texts]
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)
        # BGE pools with the [CLS] token, the first position of the last hidden state.
        cls = self._model.first(texts)
        unit: NDArray[np.float32] = cls / np.linalg.norm(cls, axis=1, keepdims=True)
        return unit


@cache
def embedder() -> Encoder:
    return BgeEncoder() if _backend() == "torch" else OnnxBgeEncoder()


class Scorer(Protocol):
    def score(self, query: str, passages: list[str]) -> list[float]:
        """Relevance of each passage to the query; higher is better."""
        ...


class MiniLMScorer:
    def __init__(self) -> None:
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(RERANK_MODEL, device="cpu")

    def score(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        return [float(s) for s in self._model.predict([(query, p) for p in passages])]


class OnnxMiniLMScorer:
    def __init__(self) -> None:
        self._model = _OnnxModel(RERANK_MODEL)

    def score(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        return [float(s) for s in self._model.first([(query, p) for p in passages])]


@cache
def reranker() -> Scorer:
    return MiniLMScorer() if _backend() == "torch" else OnnxMiniLMScorer()
