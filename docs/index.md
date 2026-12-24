# ovos-tts-server documentation

<!-- agent-hint
covers: the reading order of the pages and the path of one request
source: ovos_tts_server/__init__.py, ovos_tts_server/__main__.py
generated: no
verify: python3 docs/check_examples.py
see: README.md
-->

`ovos-tts-server` gives any OpenVoiceOS TTS plugin an HTTP interface.
For the install steps and the first request, read the [README](../README.md).

```mermaid
flowchart LR
    client[Client] --> route[Native or compatibility route]
    route --> dialog[Dialog transformers]
    dialog --> plugin[TTS plugin]
    plugin --> tts[TTS transformers]
    tts --> convert[Format conversion on some routes]
    convert --> client
```

Transformers run only when `mycroft.conf` names them.

| Page | What you get there |
| :--- | :--- |
| [Configuration](configuration.md) | Command line options, `mycroft.conf` keys, voice, language and cache |
| [HTTP API](http-api.md) | The endpoints of the server itself |
| [API compatibility](api-compatibility.md) | Each compatibility route, its parameters and client code |
| [Audio formats](audio-formats.md) | Which format each request returns |
| [Transformer pipelines](transformers.md) | Text and audio plugins that run around synthesis |
| [AI agents](ai-agents.md) | MCP and UTCP, with client recipes |
| [Python use](python.md) | The classes and functions of the package |
| [Docker](custom-container.md) | The container image and how to change its plugin |
