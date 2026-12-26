# Audio formats

<!-- agent-hint
covers: which format each endpoint returns, and convert_audio()
source: ovos_tts_server/audio_utils.py, ovos_tts_server/routers/
generated: no
verify: python3 docs/check_examples.py
see: docs/api-compatibility.md
-->

This page tells you which audio format a request returns, and what to install for it.

A TTS plugin writes one format, usually WAV or MP3.

| Endpoints | Format of the answer |
| :--- | :--- |
| Native endpoints, MCP and UTCP | The format of the plugin |
| Coqui and MaryTTS | The format of the plugin, always labelled `audio/wav` |
| ElevenLabs, OpenAI, Google, Polly, Azure, Cartesia, Deepgram and PlayHT | The format that the request selects |

## Install for conversion

```bash
uv pip install --prerelease=allow "ovos-tts-server[audio]"
```

The command selects the prerelease, because the stable release cannot convert plugin audio that is not WAV.

The `audio` extra installs `pydub`. Install the `ffmpeg` program too: `pydub` uses it for compressed formats.
Without `pydub`, a request for a compressed format gets WAV audio.
The content type is then `audio/wav`, except on the Polly route, which keeps the type of the requested format.

When the plugin writes a format other than WAV, a converting route first changes it to WAV.
This step needs the `ffmpeg` program.

The ElevenLabs `pcm_*` and `ulaw_*` formats need no `pydub`.

## `convert_audio`

The vendor routes call `convert_audio(wav_path, fmt)` in `ovos_tts_server.audio_utils`.
It returns the audio bytes and the content type. It reads `fmt` without regard to case.

`wav` and `pcm` return a WAV file with the type `audio/wav`. Each other value is a `pydub` export format.

<!-- check: map audio_utils.py _AUDIO_MIME_TYPES -->
| `fmt` | Content type |
| :--- | :--- |
| `wav` | `audio/wav` |
| `mp3` | `audio/mpeg` |
| `ogg` | `audio/ogg` |
| `flac` | `audio/flac` |
| `aac` | `audio/aac` |

A value that is not in the table gets the type `audio/<fmt>`.

Do not request `aac`. `ffmpeg` has no output format with that name, so with `pydub` installed the request fails with status `500`.
Use `mp3`, `ogg`, `opus` or `flac`.
See [issue #187](https://github.com/OpenVoiceOS/ovos-tts-server/issues/187).

---
[← API compatibility](api-compatibility.md) · [Home](index.md) · [Next →](transformers.md)
