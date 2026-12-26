# AI agents

<!-- agent-hint
covers: the MCP endpoint, the UTCP manual and client recipes
source: ovos_tts_server/mcp_server.py, ovos_tts_server/utcp.py, test/end2end/test_e2e_mcp_utcp.py
generated: no
verify: python3 docs/check_examples.py
see: docs/http-api.md
-->

This page shows how an AI agent makes the server speak.

- **MCP** (Model Context Protocol). With `--mcp`, the server has an MCP endpoint at `/mcp` with one tool,
  `synthesize`. The tool returns the audio inside its answer.
- **UTCP** (Universal Tool Calling Protocol). Each server has a manual at `GET /utcp`.
  A UTCP client reads it and calls the HTTP endpoints directly.

## Start a server with MCP

```bash
uv pip install --prerelease=allow "ovos-tts-server[mcp]" ovos-tts-plugin-espeakng
ovos-tts-server --engine ovos-tts-plugin-espeakng --host 127.0.0.1 --mcp
```

The command selects the prerelease, because the stable release has an older MCP endpoint.

## Claude Code

```bash
claude mcp add --transport http ovos-tts http://localhost:9666/mcp
claude mcp get ovos-tts
```

Then ask Claude Code to call the `synthesize` tool. The answer holds the whole audio file as base64,
so keep the text short.

## Claude Desktop

`claude_desktop_config.json` starts local processes. The `mcp-remote` bridge, which needs Node.js, connects it to the URL:

```json
{
  "mcpServers": {
    "ovos-tts": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://localhost:9666/mcp"]
    }
  }
}
```

Restart Claude Desktop after the change.

## opencode

Put this in `opencode.json` in your project directory, then run `opencode mcp list`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "ovos-tts": {
      "type": "remote",
      "url": "http://localhost:9666/mcp",
      "enabled": true
    }
  }
}
```

## Mistral Vibe

Put this in `~/.vibe/config.toml`, then start `vibe`:

```toml
[[mcp_servers]]
name = "ovos-tts"
transport = "streamable-http"
url = "http://localhost:9666/mcp"
```

## An OpenVoiceOS persona or agent

[ovos-tool-adapters](https://github.com/OpenVoiceOS/ovos-tool-adapters) makes an OpenVoiceOS toolbox
from an MCP or UTCP server.
A loop engine of [ovos-agentic-loop](https://github.com/OpenVoiceOS/ovos-agentic-loop) gives the toolbox to the persona.

```bash
uv pip install --prerelease=allow "ovos-persona>=0.8.0a1" ovos-agentic-loop "ovos-tool-adapters[mcp,utcp]" ovos-openai-plugin
```

The command selects the prerelease, because the stable releases cannot run a loop with these toolboxes.

For MCP, use a persona file like this one. The toolbox settings go inside the section of the loop.
Set `api_url` and `model` for your language model:

```json
{
  "name": "speaker",
  "handlers": ["ovos-native-toolcall-loop"],
  "ovos-native-toolcall-loop": {
    "brain": "ovos-chat-openai-plugin",
    "ovos-chat-openai-plugin": {"api_url": "http://localhost:8081/v1", "model": "<your model>"},
    "toolboxes": ["ovos-mcp-toolbox"],
    "ovos-mcp-toolbox": {"transport": "http", "url": "http://localhost:9666/mcp", "timeout": 30}
  }
}
```

For UTCP, the server needs no `--mcp`. Replace the last two keys of the loop section with these:

```json
{
  "toolboxes": ["ovos-utcp-toolbox"],
  "ovos-utcp-toolbox": {
    "utcp_config": {
      "manual_call_templates": [
        {"name": "ovos_tts", "call_template_type": "http",
         "url": "http://localhost:9666/utcp", "http_method": "GET"}
      ]
    },
    "timeout": 30
  }
}
```

The [technical manual](https://openvoiceos.github.io/beta-technical-manual/ai-agent-persona-uses-tools/) shows the full setup.

## Your own UTCP client

```bash
uv pip install "utcp>=1.2.0" "utcp-http>=1.1.14"
```

```python
import asyncio
import base64
from utcp.utcp_client import UtcpClient
from utcp.data.utcp_client_config import UtcpClientConfig


async def main():
    config = UtcpClientConfig(manual_call_templates=[{
        "name": "ovos_tts",
        "call_template_type": "http",
        "url": "http://localhost:9666/utcp",
        "http_method": "GET",
    }])
    client = await UtcpClient.create(config=config)
    result = await client.call_tool("ovos_tts.tts_synthesize_v2",
                                    {"utterance": "Hello from a UTCP agent."})
    with open("hello.wav", "wb") as f:
        f.write(base64.b64decode(result["data"]))

asyncio.run(main())
```

## Your own MCP client

```bash
uv pip install "mcp>=2.3.0"
```

```python
import asyncio
import base64
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    async with streamable_http_client("http://localhost:9666/mcp") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("synthesize", {"text": "Hello from the MCP endpoint."})
            with open("hello.wav", "wb") as f:
                f.write(base64.b64decode(result.structured_content["data"]))

asyncio.run(main())
```

## MCP reference

The endpoint is `http://HOST:9666/mcp`, with the streamable HTTP transport. `/mcp` and `/mcp/` both work
with no redirect. The server has no SSE transport. The MCP server name is `ovos-tts`.

<!-- check: mcp-args -->
| Argument of `synthesize` | Required | Content |
| :--- | :--- | :--- |
| `text` | yes | The text to speak. It must have a character that is not a space. |
| `voice` | no | A voice name of the plugin |
| `lang` | no | A language code, for example `en-us` |

<!-- check: mcp-result -->
| Result key | Content |
| :--- | :--- |
| `mime_type` | The type of the audio file, for example `audio/wav` or `audio/mpeg` |
| `data` | The audio file as base64 |
| `path` | The path of the file on the server machine |
| `phonemes` | The phonemes from the plugin, or `null` |

## UTCP reference

The manual has `utcp_version` `1.0.0`. Its `manual_version` is the version of the package.
Each tool returns JSON, because a UTCP client reads another answer as text.

<!-- check: utcp-tools -->
| Tool | HTTP call | Inputs |
| :--- | :--- | :--- |
| `tts_status` | `GET /status` | none |
| `tts_synthesize_v2` | `GET /v2/synthesize/json` | `utterance`, `voice`, `lang` |

`utterance` is required. The manual builds its URLs from the address of the request.

## Behind a reverse proxy

- Forward the original `Host` header. In nginx: `proxy_set_header Host $host;`.
- The server takes `https` from `X-Forwarded-Proto` only from a trusted address.
  By default, that is the loopback address of the same machine.
  For a proxy on another machine, set `FORWARDED_ALLOW_IPS` to its address before you start the server.
- Serve the server at the root of its host name. The manual does not include a path prefix.

## Security

No endpoint has authentication, and this includes `/mcp` and `/utcp`. Any client that can reach the port
can synthesize speech. Do not put the server on the internet without a proxy that adds authentication and TLS.

## Problems

| Symptom | Cause and fix |
| :--- | :--- |
| `/mcp` returns `404` | The server started without `--mcp`, or the `mcp` extra is missing. |
| The log shows `MCP support not available` | Install `ovos-tts-server[mcp]`. |
| `GET /mcp/` returns `400` | A browser or `curl` sent the request. Use an MCP client. |
| A UTCP client cannot read an answer | It called an audio endpoint. Call `tts_synthesize_v2`. |

---
[← Transformer pipelines](transformers.md) · [Home](index.md) · [Next →](python.md)
