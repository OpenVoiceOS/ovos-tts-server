# Python use

<!-- agent-hint
covers: the public classes and functions of the package
source: ovos_tts_server/__init__.py, ovos_tts_server/audio_utils.py, ovos_tts_server/mcp_server.py, ovos_tts_server/utcp.py
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md
-->

Use these functions to run the server inside your own program, or to add routes to it.

## Example

```python
import uvicorn

from ovos_tts_server import start_tts_server

app, engine = start_tts_server("ovos-tts-plugin-espeakng")
audio_path, phonemes = engine.synthesize("hello world")
uvicorn.run(app, host="127.0.0.1", port=9666)
```

`app` is a FastAPI application. `engine` is a `TTSEngineWrapper`.

## Functions

<!-- check: signatures -->
| Function | Module | Parameters |
| :--- | :--- | :--- |
| `start_tts_server` | `ovos_tts_server` | `tts_plugin, cache=False, enable_mcp=False, lang=None` |
| `create_app` | `ovos_tts_server` | `tts_engine, enable_mcp=False` |
| `TTSEngineWrapper` | `ovos_tts_server` | `plugin_name, cache=False, lang=None` |
| `convert_audio` | `ovos_tts_server.audio_utils` | `wav_path, fmt` |
| `audio_mime_type` | `ovos_tts_server.audio_utils` | `path` |
| `build_mcp` | `ovos_tts_server.mcp_server` | `engine` |
| `mount_mcp` | `ovos_tts_server.mcp_server` | `app, engine, path="/mcp"` |
| `build_utcp_manual` | `ovos_tts_server.utcp` | `engine, base_url` |
| `make_utcp_router` | `ovos_tts_server.utcp` | `engine` |

- `start_tts_server` makes the wrapper and the application, and returns both.
- `create_app` builds the application for a wrapper that you made.
- `build_mcp` and `mount_mcp` need the `mcp` extra.

Each module in `ovos_tts_server.routers` has a `make_..._router(engine)` function that returns a FastAPI router.
`ovos_tts_server.utcp_manual` is a deprecated alias of `ovos_tts_server.utcp`.

## `TTSEngineWrapper`

| Member | Content |
| :--- | :--- |
| `synthesize(utterance, **kwargs)` | Returns the path of the audio file and the phonemes, or `None` for the phonemes |
| `langs` | The languages that the plugin reports, or the default language |
| `voices` | The `available_voices` of the plugin, or an empty list |
| `lang` | The default language |
| `plugin_name` | The name of the plugin |

`synthesize` runs the transformer chains and removes the SSML tags that the plugin does not support.
It blocks. In asynchronous code, call it in a worker thread.

---
[← AI agents](ai-agents.md) · [Home](index.md) · [Next →](custom-container.md)
