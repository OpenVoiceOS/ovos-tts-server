# Audio Format Conversion

TTS plugins produce WAV. When a client asks for another container (mp3, ogg, and others), the compat routers convert it with a single helper.

## `convert_audio(wav_path, fmt)`: `ovos_tts_server/audio_utils.py`

```python
def convert_audio(wav_path: str, fmt: str) -> Tuple[bytes, str]:
    ...
```

**Returns:** `(audio_bytes, mime_type)`.

### Format handling

| `fmt` value | Behavior | MIME type |
| :--- | :--- | :--- |
| `"wav"` or `"pcm"` | WAV bytes returned directly (no conversion) | `audio/wav` |
| `"mp3"` | pydub export as MP3 | `audio/mpeg` |
| `"ogg"` | pydub export as OGG | `audio/ogg` |
| `"flac"` | pydub export as FLAC | `audio/flac` |
| `"opus"` | pydub export as Ogg Opus | `audio/opus` |
| `"aac"` | pydub export as AAC | `audio/aac` |
| any other | pydub export, MIME `audio/<fmt>` | `audio/<fmt>` |

The function lower-cases the `fmt` argument before matching.

### `pydub` is optional

`pydub` lives in the `[audio]` extra (`[project.optional-dependencies] audio = ["pydub"]`). Install it to enable non-WAV output:

```bash
pip install --pre "ovos-tts-server[audio]"
```

When `pydub` is absent, any non-WAV request degrades gracefully. The server returns the original WAV bytes with MIME type `audio/wav`. The request still succeeds; the client receives WAV instead of the requested container, and the server log has a warning. The Google route names the encoding of the audio in `audioConfig.audioEncoding`.

### `ffmpeg`

`pydub` runs `ffmpeg` for each format other than WAV. The server also runs it when an engine makes another format and the client asks for WAV. When `ffmpeg` is not installed, the server answers `501` and names it.

### Vendor format strings

Each compat router normalizes its vendor's format identifier to one of the `fmt` values above before calling `convert_audio()`, for example ElevenLabs' `mp3_44100_128` to `mp3`, Google's `LINEAR16` to `wav` and `OGG_OPUS` to `opus`, Polly's `ogg_vorbis` to `ogg`. [api-compatibility.md](api-compatibility.md) documents those mappings per vendor.

---
[← Transformers](transformers.md) · [Home](index.md)
