# Licensed under the Apache License, Version 2.0
"""A client learns which audio it got, and why a conversion failed."""
import base64
import logging
import subprocess
import sys
import wave

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ovos_tts_server import audio_utils
from ovos_tts_server.routers.coqui import make_coqui_router
from ovos_tts_server.routers.google_tts import make_google_tts_router
from ovos_tts_server.routers.marytts import make_marytts_router

MP3 = b"ID3\x03\x00\x00\x00\x00\x00\x00mp3-frames"


@pytest.fixture
def wav(tmp_path):
    path = tmp_path / "speech.wav"
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x01\x00" * 1600)
    return path


@pytest.fixture
def mp3(tmp_path):
    path = tmp_path / "speech.mp3"
    path.write_bytes(MP3)
    return path


@pytest.fixture
def no_pydub(monkeypatch):
    monkeypatch.setitem(sys.modules, "pydub", None)  # the import raises ImportError


def _client(path, make_router):
    class Engine:
        langs, lang, voices, plugin_name = ["en-US"], "en-US", [], "stub"

        def synthesize(self, utterance, **kwargs):
            return str(path), None

    app = FastAPI()
    app.include_router(make_router(Engine()))
    return TestClient(app, raise_server_exceptions=False)


def _google(path, encoding):
    reply = _client(path, make_google_tts_router).post(
        "/google-tts/v1/text:synthesize",
        json={"input": {"text": "hello"}, "audioConfig": {"audioEncoding": encoding}})
    assert reply.status_code == 200, reply.text
    return reply.json()


@pytest.mark.parametrize("encoding", ["MP3", "OGG_OPUS", "LINEAR16", "MULAW"])
def test_google_names_the_wav_that_it_sends(wav, no_pydub, encoding):
    reply = _google(wav, encoding)
    assert base64.b64decode(reply["audioContent"]) == wav.read_bytes()
    assert reply["audioConfig"] == {"audioEncoding": "LINEAR16"}


@pytest.mark.parametrize("encoding", ["MP3", "OGG_OPUS"])
def test_google_names_the_converted_audio(wav, monkeypatch, encoding):
    asked = []

    class AudioSegment:
        @classmethod
        def from_wav(cls, path):
            return cls()

        def export(self, buf, format):
            asked.append(format)
            buf.write(b"converted")

    monkeypatch.setitem(sys.modules, "pydub", type("pydub", (), {"AudioSegment": AudioSegment}))
    reply = _google(wav, encoding)
    assert base64.b64decode(reply["audioContent"]) == b"converted"
    assert reply["audioConfig"] == {"audioEncoding": encoding}
    assert asked == [{"MP3": "mp3", "OGG_OPUS": "opus"}[encoding]]


@pytest.mark.parametrize("make_router, url", [
    (make_coqui_router, "/coqui/api/tts?text=hello"),
    (make_marytts_router, "/marytts/process?INPUT_TEXT=hello"),
], ids=["coqui", "marytts"])
def test_a_route_that_sends_the_file_names_its_type(wav, mp3, make_router, url):
    for path, mime in ((wav, "audio/wav"), (mp3, "audio/mpeg")):
        reply = _client(path, make_router).get(url)
        assert reply.status_code == 200
        assert reply.content == path.read_bytes()
        assert reply.headers["content-type"] == mime


def test_the_log_says_why_the_client_gets_wav(wav, no_pydub, monkeypatch):
    warnings = []
    monkeypatch.setattr(audio_utils, "LOG", logging.getLogger("tts"), raising=False)
    monkeypatch.setattr(logging.getLogger("tts"), "warning", warnings.append)
    assert audio_utils.convert_audio(str(wav), "mp3") == (wav.read_bytes(), "audio/wav")
    assert len(warnings) == 1
    assert "ovos-tts-server[audio]" in warnings[0]


def test_a_missing_ffmpeg_is_named(mp3, no_pydub, monkeypatch):
    """The engine makes MP3 and the client asks for WAV."""
    def run(cmd, **kwargs):
        raise FileNotFoundError(2, "No such file or directory", cmd[0])

    monkeypatch.setattr(subprocess, "run", run)
    reply = _client(mp3, make_google_tts_router).post(
        "/google-tts/v1/text:synthesize",
        json={"input": {"text": "hello"}, "audioConfig": {"audioEncoding": "LINEAR16"}})
    assert reply.status_code == 501
    assert "ffmpeg" in reply.json()["detail"]


def test_a_missing_ffmpeg_is_named_when_pydub_calls_it(wav, monkeypatch):
    class AudioSegment:
        @classmethod
        def from_wav(cls, path):
            return cls()

        def export(self, buf, format):
            raise FileNotFoundError(2, "No such file or directory", "ffmpeg")

    monkeypatch.setitem(sys.modules, "pydub", type("pydub", (), {"AudioSegment": AudioSegment}))
    reply = _client(wav, make_google_tts_router).post(
        "/google-tts/v1/text:synthesize", json={"input": {"text": "hello"}})
    assert reply.status_code == 501
    assert "ffmpeg" in reply.json()["detail"]
