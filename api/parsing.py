"""Parse untrusted uploads in a child process with a time limit and a memory cap.

A crafted PDF can make a parser loop or allocate without bound. Running it in
a separate process means we can kill it, and the API process never holds the
parser's state.
"""

import multiprocessing as mp
import sys
from multiprocessing.connection import Connection

from engine.loaders import Page, UnsupportedFileError, load

TIMEOUT_SECONDS = 20
MEMORY_LIMIT_BYTES = 1024 * 1024 * 1024


class ParseError(ValueError):
    """The message is safe to show to the uploader."""


def _limit_memory() -> None:
    if sys.platform != "win32":  # RLIMIT_AS doesn't exist on Windows
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))


def _child(data: bytes, conn: Connection) -> None:
    _limit_memory()
    try:
        conn.send(("ok", load(data)))
    except UnsupportedFileError as exc:
        conn.send(("rejected", str(exc)))
    except MemoryError:
        conn.send(("rejected", "The file needs too much memory to read."))
    except Exception:
        conn.send(("rejected", "The file couldn't be read. It may be damaged."))
    finally:
        conn.close()


def parse_in_subprocess(data: bytes, timeout: float = TIMEOUT_SECONDS) -> list[Page]:
    parent, child = mp.get_context("spawn").Pipe(duplex=False)
    process = mp.get_context("spawn").Process(target=_child, args=(data, child), daemon=True)
    process.start()
    child.close()
    try:
        if not parent.poll(timeout):
            raise ParseError(f"Reading the file took longer than {timeout:.0f} seconds.")
        status, payload = parent.recv()
    except EOFError as exc:  # the child died, most likely from the memory cap
        raise ParseError("The file couldn't be read. It may be too complex.") from exc
    finally:
        if process.is_alive():
            process.kill()
        process.join(timeout=5)
        parent.close()
    if status != "ok":
        raise ParseError(payload)
    pages: list[Page] = payload
    return pages
