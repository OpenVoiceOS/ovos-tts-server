# Licensed under the Apache License, Version 2.0
"""Temporary files that live as long as the request that made them."""
import shutil
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from typing import List, Optional

# A worker thread gets a copy of the context, and so the same list.
_request_dirs: ContextVar[Optional[List[str]]] = ContextVar("request_dirs", default=None)


def make_request_dir() -> str:
    """Make a temporary directory that is removed at the end of the request.

    Outside a request nothing removes it: the caller owns it.
    """
    path = tempfile.mkdtemp(prefix="ovos-tts-server-")
    dirs = _request_dirs.get()
    if dirs is not None:
        dirs.append(path)
    return path


@contextmanager
def request_files():
    """Remove the directories of :func:`make_request_dir` at the end of the block."""
    dirs: List[str] = []
    token = _request_dirs.set(dirs)
    try:
        yield
    finally:
        _request_dirs.reset(token)
        for path in dirs:
            shutil.rmtree(path, ignore_errors=True)


class RequestFilesMiddleware:
    """ASGI middleware that removes the files of a request after its response."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        with request_files():
            await self.app(scope, receive, send)
