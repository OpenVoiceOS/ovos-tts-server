# HTTP API

<!-- agent-hint
covers: the native endpoints, the UTCP manual route and the MCP mount
source: ovos_tts_server/__init__.py, ovos_tts_server/utcp.py, ovos_tts_server/mcp_server.py
generated: no
verify: python3 docs/check_examples.py
see: docs/api-compatibility.md
-->

This page lists the endpoints that belong to the server itself.
The vendor routes are in [API compatibility](api-compatibility.md).

## Synthesize

```bash
curl "http://localhost:9666/v2/synthesize?utterance=hello%20world" -o hello.wav
```

<!-- check: routes -->
| Method | Path | Returns |
| :--- | :--- | :--- |
| `GET` | `/status` | JSON with the state of the server |
| `GET` | `/v2/synthesize` | The audio file of the plugin |
| `GET` | `/v2/synthesize/json` | JSON with the audio as base64 |
| `GET` | `/synthesize/{utterance}` | The audio file of the plugin. The text is part of the path. |
| `GET` | `/utcp` | The [UTCP manual](ai-agents.md) |
| `ANY` | `/mcp` | The MCP endpoint, only with `--mcp` |

Put the text in the `utterance` query parameter, or in the path of `/synthesize/{utterance}`.
Each other query parameter goes to the plugin, for example `voice` or `lang`.
The [configuration page](configuration.md#voice-and-language-of-a-request) tells you which options the plugin gets.

The server returns the file in the format that the plugin writes, for example WAV or MP3.
It does not convert the format on these endpoints.

`/v2/synthesize` and `/v2/synthesize/json` return status `400` when `utterance` is missing:

```json
{"error": "Missing utterance"}
```

## JSON answer

`/v2/synthesize/json` is for clients that read only JSON or text. The server streams the body.

<!-- check: json-answer -->
| Key | Content |
| :--- | :--- |
| `mime_type` | The type of the audio file, for example `audio/wav` or `audio/mpeg` |
| `phonemes` | The phonemes from the plugin, or `null` |
| `data` | The audio file as base64 |

## Status

```bash
curl http://localhost:9666/status
```

<!-- check: status -->
| Key | Content |
| :--- | :--- |
| `status` | `ok` |
| `plugin` | The name of the loaded plugin |
| `langs` | The languages that the plugin reports |
| `default_lang` | The default language of the server |
| `default_model` | The `model` key of the plugin block, or the default that the plugin sets there, or `null` |
| `default_voice` | The `voice` key of the plugin block, or the default that the plugin sets there, or `null` |

## Browser access and authentication

The server accepts requests from all browser origins.
No endpoint has authentication. To give other machines access, put a reverse proxy with authentication and TLS
in front of the server.

---
[← Configuration](configuration.md) · [Home](index.md) · [Next →](api-compatibility.md)
