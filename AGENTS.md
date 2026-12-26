# Agent notes: ovos-tts-server

A FastAPI server that serves one OpenVoiceOS TTS plugin over HTTP, with vendor-compatible routes, MCP and UTCP.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_tts_server/__init__.py` | `TTSEngineWrapper`, `create_app`, `start_tts_server`, native endpoints |
| `ovos_tts_server/__main__.py` | Command line of `ovos-tts-server` |
| `ovos_tts_server/routers/` | One module for each vendor API. `azure_ws.py` is not registered. |
| `ovos_tts_server/audio_utils.py` | Format conversion and content types |
| `ovos_tts_server/mcp_server.py` | MCP tool and mount |
| `ovos_tts_server/utcp.py` | UTCP manual. `utcp_manual.py` is a deprecated alias. |
| `ovos_tts_server/version.py` | Version. The release workflows write it. Do not edit it. |
| `test/unittests/`, `test/end2end/` | Tests with fake engines |
| `test/integration/` | Vendor SDKs against a local server |
| `examples/` | One client script for each vendor |
| `Dockerfile`, `docker-compose.yml`, `config/` | Container build |
| `docs/` | Pages, and `check_examples.py` |

## Setup and tests

The commands that `.github/workflows/build-tests.yml` runs, in a local form:

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test,mcp]"
.venv/bin/pytest test
```

The PlayHT test runs in its own job. `pyht` and `fastmcp` need different `websockets` versions,
so use a second environment for it:

```bash
uv venv .venv-playht
uv pip install --python .venv-playht/bin/python --prerelease=allow -e ".[test,playht]"
.venv-playht/bin/pytest test/integration/test_playht_live.py
```

## Checks in CI

| Workflow | Rule |
| :--- | :--- |
| `build-tests.yml` | The package builds and the tests pass on each Python version that the file lists |
| `coverage.yml` | Coverage of `ovos_tts_server` is at least 90 percent |
| `lint.yml` | Runs `ruff check`. It reports and does not block. |
| `license_check.yml`, `pip_audit.yml`, `repo-health.yml`, `release-preview.yml` | Shared OpenVoiceOS checks |

Docs check, which reads the source and compares it with the tables in the pages:

```bash
python3 docs/check_examples.py
```

## Rules that the tests enforce

- A synthesis call in an asynchronous route runs in a worker thread (`test_concurrency.py`, `test_server.py`).
- `uvicorn` must resolve a WebSocket implementation, so `websockets` stays a dependency (`test_server.py`).
- Each UTCP tool returns JSON (`test_utcp.py`).
- `/mcp` and `/mcp/` answer with no redirect (`test_mcp_server.py`).
- With no `--lang`, the server does not force a language on the plugin (`test_main.py`, `test_engine_wrapper.py`).

## Changes

- Branch from `dev`, and open the pull request against `dev`.
- Use conventional commit titles. The release workflows read them.
- When you change a route, a request field or a default, update the page in `docs/` and run the docs check.
