# Licensed under the Apache License, Version 2.0
"""The files of a TTS transformer live as long as the request that made them."""
import asyncio
import os
import tempfile
import wave
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from ovos_tts_server import TTSEngineWrapper, create_app


class SoxLikeTransformer:
    """Writes its result beside its input, as ovos-tts-transformer-sox-plugin does."""
    plugins = ("sox",)

    def transform(self, wav_file, context=None):
        with open(wav_file, "rb") as src, open(wav_file + ".mutated.wav", "wb") as dst:
            dst.write(src.read())
        return wav_file + ".mutated.wav", {}


@pytest.fixture
def temp_dir(tmp_path, monkeypatch):
    path = tmp_path / "tmp"
    path.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(path))
    return path


@pytest.fixture
def cached(tmp_path):
    path = tmp_path / "cached.wav"
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x01\x00" * 100)
    return path


@pytest.fixture
def wrapper(cached):
    plugin = MagicMock()
    engine = plugin.return_value
    engine.available_languages = ["en-us"]
    engine.available_voices = []
    engine.config = {}
    engine.validate_ssml.side_effect = lambda text: text
    engine.synth.return_value = (MagicMock(path=str(cached)), None)
    with patch("ovos_tts_server.load_tts_plugin", return_value=plugin), \
            patch("ovos_tts_server.Configuration", return_value={}):
        wrapper = TTSEngineWrapper("fake-tts")
    wrapper.tts_transformers = SoxLikeTransformer()
    return wrapper


@pytest.mark.parametrize("method, url, body", [
    ("GET", "/synthesize/hello", None),
    ("GET", "/v2/synthesize?utterance=hello", None),
    ("GET", "/v2/synthesize/json?utterance=hello", None),
    ("POST", "/openai/v1/audio/speech",
     {"input": "hello", "model": "tts-1", "voice": "alloy", "response_format": "wav"}),
    ("GET", "/marytts/process?INPUT_TEXT=hello", None),
])
def test_a_request_leaves_no_file(wrapper, cached, temp_dir, method, url, body):
    client = TestClient(create_app(wrapper))
    for _ in range(3):
        response = client.request(method, url, json=body)
        assert response.status_code == 200
        if response.headers["content-type"].startswith("audio/"):
            assert response.content == cached.read_bytes()
    assert os.listdir(temp_dir) == []
    assert cached.exists()


def test_a_failed_request_leaves_no_file(wrapper, temp_dir):
    client = TestClient(create_app(wrapper), raise_server_exceptions=False)
    with patch("ovos_tts_server.routers.openai_tts.convert_audio", side_effect=OSError):
        response = client.post("/openai/v1/audio/speech", json={
            "input": "hello", "model": "tts-1", "voice": "alloy"})
    assert response.status_code == 500
    assert os.listdir(temp_dir) == []


def test_the_mcp_tool_leaves_no_file(wrapper, cached, temp_dir):
    import fastmcp
    from ovos_tts_server.mcp_server import build_mcp

    async def call():
        async with fastmcp.Client(build_mcp(wrapper)) as client:
            return (await client.call_tool("synthesize", {"text": "hello"})).structured_content

    result = asyncio.run(call())
    assert result["data"]
    assert result["path"] is None
    assert os.listdir(temp_dir) == []


def test_a_direct_caller_keeps_the_file(wrapper, cached, temp_dir):
    path, _ = wrapper.synthesize("hello")
    with open(path, "rb") as f:
        assert f.read() == cached.read_bytes()
