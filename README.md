# OpenVoiceOS TTS Server

<!-- agent-hint
covers: what ovos-tts-server does, install, start, client configuration and the links into docs/
source: ovos_tts_server/__main__.py, ovos_tts_server/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

[![PyPI](https://img.shields.io/pypi/v/ovos-tts-server)](https://pypi.org/project/ovos-tts-server/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE.md)

`ovos-tts-server` serves an [OpenVoiceOS](https://github.com/OpenVoiceOS) text-to-speech (TTS) plugin over HTTP.
One server loads one plugin.

The server has its own endpoints and compatibility routes for ElevenLabs, OpenAI, Coqui, Google Cloud TTS,
Amazon Polly, Azure, MaryTTS, Cartesia, Deepgram Aura and PlayHT clients.
It also publishes a UTCP manual, and it can serve MCP to AI agents.

## Install

```bash
uv pip install --prerelease=allow ovos-tts-server ovos-tts-plugin-espeakng
```

The command selects the prerelease, because the stable release on PyPI lacks parts that these pages describe.
The transformer pipelines and `/v2/synthesize/json` are two of those parts.

The server needs one TTS plugin. This example uses the
[espeak-ng plugin](https://github.com/OpenVoiceOS/ovos-tts-plugin-espeakng).
That plugin also needs the `espeak-ng` program on the system.

| Extra | What it adds |
| :--- | :--- |
| `ovos-tts-server[audio]` | `pydub`, for MP3, Ogg and FLAC output on the compatibility routes |
| `ovos-tts-server[mcp]` | `fastmcp`, for the MCP endpoint |
| `ovos-tts-server[playht]` | `pyht`, the PlayHT client SDK |

## Quickstart

Start the server:

```bash
ovos-tts-server --engine ovos-tts-plugin-espeakng
```

`--engine` is required. The server listens on `0.0.0.0` port `9666`, so the network can reach it.
It has no authentication. Add `--host 127.0.0.1` to accept only local clients.

Ask it to speak from a second terminal:

```bash
curl "http://localhost:9666/v2/synthesize?utterance=hello%20world" -o hello.wav
curl http://localhost:9666/status
```

The first command writes the audio file of the plugin to `hello.wav`.
The second command returns the plugin name, its languages, and the default language, model and voice.

## Use it from OpenVoiceOS

The companion plugin [ovos-tts-plugin-server](https://github.com/OpenVoiceOS/ovos-tts-server-plugin)
sends the speech of a device to your server. Put this in the `mycroft.conf` of the device,
with the address of your server:

```json
{
  "tts": {
    "module": "ovos-tts-plugin-server",
    "ovos-tts-plugin-server": {
      "host": "http://192.168.1.10:9666"
    }
  }
}
```

With no `host`, that plugin uses public OpenVoiceOS servers.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Configuration](docs/configuration.md) | Command line options, `mycroft.conf` keys, voice, language and cache |
| [HTTP API](docs/http-api.md) | The endpoints of the server itself |
| [API compatibility](docs/api-compatibility.md) | Each compatibility route, its parameters and client code |
| [Audio formats](docs/audio-formats.md) | Which format each request returns |
| [Transformer pipelines](docs/transformers.md) | Text and audio plugins that run around synthesis |
| [AI agents](docs/ai-agents.md) | MCP and UTCP, with client recipes |
| [Python use](docs/python.md) | The classes and functions of the package |
| [Docker](docs/custom-container.md) | The container image and how to change its plugin |
| [OpenVoiceOS technical manual](https://openvoiceos.github.io/beta-technical-manual/tts-server/) | The TTS server in the OpenVoiceOS system |

## Credits

Developed by [TigreGótico](https://tigregotico.pt) for [OpenVoiceOS](https://openvoiceos.org).

[![NGI0 Commons Fund](./ngi.png)](https://nlnet.nl/project/OpenVoiceOS)

This project was funded through the [NGI0 Commons Fund](https://nlnet.nl/commonsfund),
a fund established by [NLnet](https://nlnet.nl) with financial support from the
European Commission's [Next Generation Internet](https://ngi.eu) programme, under
the aegis of [DG Communications Networks, Content and Technology](https://commission.europa.eu/about-european-commission/departments-and-executive-agencies/communications-networks-content-and-technology_en)
under grant agreement No [101135429](https://cordis.europa.eu/project/id/101135429).

## License

[Apache 2.0](LICENSE.md)
