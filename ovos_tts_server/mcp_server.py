# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Optional MCP server for ovos-tts-server.

Exposes a ``synthesize`` tool via the Model Context Protocol (FastMCP).
The MCP server is mounted on the existing FastAPI app at ``/mcp`` using
streamable HTTP transport (SSE-compatible).

Install the extra dependency to enable:

    pip install "ovos-tts-server[mcp]"

Then mount it onto your app before passing it to uvicorn:

    from ovos_tts_server.mcp_server import mount_mcp
    app, engine = start_tts_server(plugin_name)
    mount_mcp(app, engine)
"""

from __future__ import annotations

import base64
import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Optional

from starlette.concurrency import run_in_threadpool

from ovos_tts_server.audio_utils import audio_mime_type
from ovos_tts_server.request_files import request_files
from ovos_tts_server.version import __version__

if TYPE_CHECKING:
    from fastapi import FastAPI
    from fastmcp import FastMCP
    from ovos_tts_server import TTSEngineWrapper


def build_mcp(engine: "TTSEngineWrapper") -> "FastMCP":
    """Build and return a FastMCP instance wired to *engine*.

    Raises ImportError if the ``fastmcp`` package is not installed.
    """
    try:
        from fastmcp import FastMCP
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "MCP support requires the 'fastmcp' package: "
            "pip install \"ovos-tts-server[mcp]\""
        ) from exc

    mcp = FastMCP(
        name="ovos-tts",
        version=__version__,
        instructions=(
            "Synthesize speech using the OVOS TTS server. "
            "Call the 'synthesize' tool with the text you want spoken."
        ),
    )

    @mcp.tool(
        name="synthesize",
        description=(
            "Convert text to speech using the configured OVOS TTS engine. "
            "Returns the audio file base64-encoded, with its MIME type."
        ),
    )
    async def synthesize(
        text: str,
        voice: Optional[str] = None,
        lang: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Synthesize *text* and return the audio as a base64 artifact.

        Args:
            text: The text to synthesize (required, non-empty).
            voice: Optional voice/speaker identifier supported by the engine.
            lang: Optional BCP-47 language code (e.g. ``"en-us"``).

        Returns:
            A dict with keys:
            - ``mime_type``: MIME type of the audio file, e.g. ``"audio/wav"``
            - ``data``: base64-encoded audio bytes
            - ``path``: absolute path to the audio file on the server, or null
              when a TTS transformer made the audio
            - ``phonemes``: phoneme string returned by the engine, or null
        """
        if not text or not text.strip():
            raise ValueError("'text' must be a non-empty string")

        kwargs = {}
        if voice:
            kwargs["voice"] = voice
        if lang:
            kwargs["lang"] = lang

        def _read_audio() -> bytes:
            with open(audio_path, "rb") as fh:
                return fh.read()

        # The MCP session can outlive the HTTP request, so the files are removed here.
        with request_files():
            audio_path, phonemes = await run_in_threadpool(engine.synthesize, text, **kwargs)
            audio_bytes = await run_in_threadpool(_read_audio)

        return {
            "mime_type": audio_mime_type(audio_path),
            "data": base64.b64encode(audio_bytes).decode("ascii"),
            "path": str(audio_path) if os.path.exists(audio_path) else None,
            "phonemes": phonemes,
        }

    return mcp


class _ExactMountPath:
    """ASGI middleware that sends a request for exactly *path* to the mount at *path*.

    Starlette answers ``POST /mcp`` for a ``Mount("/mcp")`` with a 307 to
    ``/mcp/``. Behind a TLS proxy that uvicorn does not trust, the redirect
    points at ``http://`` and MCP clients refuse it.
    """

    def __init__(self, app, path: str):
        self.app = app
        self.path = path
        self.mount_root = path + "/"

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == self.path:
            scope = dict(scope, path=self.mount_root, raw_path=self.mount_root.encode())
        await self.app(scope, receive, send)


def mount_mcp(app: "FastAPI", engine: "TTSEngineWrapper", path: str = "/mcp") -> None:
    """Mount the FastMCP ASGI app onto *app* at *path*.

    This is a no-op (with a logged warning) when the ``fastmcp`` package is
    not installed, so servers that omit the ``[mcp]`` extra still start
    cleanly.

    Args:
        app: The FastAPI application to mount onto.
        engine: The live TTSEngineWrapper used for synthesis.
        path: URL prefix for the MCP server (default ``"/mcp"``).
    """
    try:
        mcp = build_mcp(engine)
        # Serve the MCP streamable-HTTP transport at the mount root so the
        # endpoint is exactly *path* (fastmcp defaults to an internal /mcp
        # sub-path, which would yield /mcp/mcp when mounted).
        mcp_app = mcp.http_app(path="/", transport="streamable-http")
        app.mount(path, mcp_app)
        app.add_middleware(_ExactMountPath, path=path)

        # Starlette does not propagate lifespan events to mounted sub-apps,
        # and the streamable transport requires its session manager running.
        from contextlib import asynccontextmanager
        _original_lifespan = app.router.lifespan_context

        @asynccontextmanager
        async def _lifespan_with_mcp(host_app):
            async with _original_lifespan(host_app):
                async with mcp_app.lifespan(mcp_app):
                    yield

        app.router.lifespan_context = _lifespan_with_mcp
    except ImportError:
        try:
            from ovos_utils.log import LOG
            LOG.warning(
                "ovos-tts-server: MCP support not available — "
                "install with: pip install \"ovos-tts-server[mcp]\""
            )
        except ImportError:
            pass
