# Licensed under the Apache License, Version 2.0
import mimetypes
import os
import subprocess
import tempfile
import wave
from contextlib import contextmanager
from typing import Tuple

from fastapi import HTTPException, status
from ovos_utils.log import LOG

# Fixed here because ``mimetypes`` answers these differently per platform
# (``audio/x-wav`` for .wav, nothing for .ogg without /etc/mime.types).
_AUDIO_MIME_TYPES = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "aac": "audio/aac",
}


# Ogg Opus files are audio/ogg (RFC 7845 section 9).
_AUDIO_FILE_MIME_TYPES = {**_AUDIO_MIME_TYPES, "opus": "audio/ogg"}


def audio_mime_type(path: str) -> str:
    """Return the MIME type of a synthesized audio file, from its extension."""
    path = os.fspath(path)
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    return (_AUDIO_FILE_MIME_TYPES.get(ext)
            or mimetypes.guess_type(path)[0]
            or "application/octet-stream")


@contextmanager
def _needs_ffmpeg():
    """Answer 501 when ffmpeg is not installed. pydub starts ffmpeg and ffprobe too."""
    try:
        yield
    except FileNotFoundError as err:
        if err.filename not in ("ffmpeg", "ffprobe"):
            raise
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED,
                            "This server cannot convert audio: ffmpeg is not installed.") from err


def _is_wav(path: str) -> bool:
    """Return True if the file can be opened as a RIFF WAV."""
    path = os.fspath(path)
    try:
        with wave.open(os.fspath(path), "rb"):
            return True
    except (wave.Error, EOFError, OSError):
        return False


def _ensure_wav(path: str) -> Tuple[str, bool]:
    """Return a path to a WAV file, transcoding non-WAV plugin output if needed.

    TTS plugins may declare a non-WAV ``audio_ext`` (e.g. an mp3-only engine),
    in which case synthesis yields audio the WAV/pydub decode path cannot read.
    This transcodes such output to a temporary WAV so downstream conversion works.

    Args:
        path: Path to the synthesized audio file.

    Returns:
        Tuple of (wav_path, is_temp). ``is_temp`` is True when ``wav_path`` is a
        freshly created temporary file the caller is responsible for removing.
    """
    path = os.fspath(path)
    if _is_wav(path):
        return path, False

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    try:
        with _needs_ffmpeg():
            try:
                from pydub import AudioSegment
                AudioSegment.from_file(path).export(tmp.name, format="wav")
            except ImportError:
                subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-i", path, tmp.name],
                    check=True,
                )
    except Exception:
        os.remove(tmp.name)
        raise
    return tmp.name, True


def convert_audio(wav_path: str, fmt: str) -> Tuple[bytes, str]:
    """Convert a synthesized audio file to the requested format.

    Args:
        wav_path: Path to the synthesized audio file. Non-WAV plugin output is
            transcoded to WAV before decoding.
        fmt: Target audio format (e.g. "mp3", "wav", "pcm", "ogg").

    Returns:
        Tuple of (audio_bytes, mime_type). Falls back to WAV on ImportError.

    Raises:
        HTTPException: 501 when the conversion needs ffmpeg and it is missing.
    """
    fmt = fmt.lower()
    src_path, is_temp = _ensure_wav(wav_path)
    try:
        with open(src_path, "rb") as f:
            wav_bytes = f.read()

        if fmt in ("wav", "pcm"):
            return wav_bytes, "audio/wav"

        try:
            from pydub import AudioSegment
            import io
            audio = AudioSegment.from_wav(src_path)
            buf = io.BytesIO()
            pydub_fmt = "mp3" if fmt == "mp3" else fmt
            with _needs_ffmpeg():
                audio.export(buf, format=pydub_fmt)
            mime = _AUDIO_MIME_TYPES.get(fmt, f"audio/{fmt}")
            return buf.getvalue(), mime
        except ImportError:
            LOG.warning(f"The client asked for {fmt} and gets WAV: pydub cannot be "
                        "imported. Install ovos-tts-server[audio].")
            return wav_bytes, "audio/wav"
    finally:
        if is_temp:
            os.remove(src_path)
