# Licensed under the Apache License, Version 2.0
"""The Content-Type of the Amazon Polly route names the bytes that it sends."""
import sys
import wave

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ovos_tts_server.routers.amazon_polly import make_amazon_polly_router

SAMPLES = b"\x01\x00" * 1600


@pytest.fixture
def client(tmp_path):
    path = tmp_path / "speech.wav"
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(SAMPLES)

    class Engine:
        def synthesize(self, utterance, **kwargs):
            return str(path), None

    app = FastAPI()
    app.include_router(make_amazon_polly_router(Engine()))
    return TestClient(app)


def _speech(client, **params):
    response = client.post("/amazon-polly/v1/speech", json={"Text": "hello", **params})
    assert response.status_code == 200
    return response


@pytest.mark.parametrize("output_format", ["mp3", "ogg_vorbis"])
def test_wav_fallback_is_labelled_wav(client, monkeypatch, output_format):
    monkeypatch.setitem(sys.modules, "pydub", None)
    response = _speech(client, OutputFormat=output_format)
    assert response.content.startswith(b"RIFF")
    assert response.headers["content-type"] == "audio/wav"


def test_pcm_has_no_wav_header(client):
    """Polly documents pcm as signed 16-bit mono little-endian samples, 16000 Hz by default."""
    response = _speech(client, OutputFormat="pcm")
    assert response.content == SAMPLES
    assert response.headers["content-type"] == "audio/pcm"


def test_pcm_uses_the_requested_sample_rate(client):
    assert len(_speech(client, OutputFormat="pcm", SampleRate="8000").content) == len(SAMPLES) // 2
