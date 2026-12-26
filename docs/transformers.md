# Transformer pipelines

<!-- agent-hint
covers: the dialog and TTS transformer chains that run around synthesis
source: ovos_tts_server/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md
-->

This page shows how to change the text before synthesis, or the audio after it, for all clients of the server.

The server runs two kinds of OpenVoiceOS transformer plugin:

- A **dialog transformer** rewrites the text before synthesis.
- A **TTS transformer** changes the audio file after synthesis.

Both run for every request: native endpoints, vendor routes, WebSocket routes, MCP and UTCP.
A plugin loads only when its name is in the `mycroft.conf` section for its kind.

## Example

This example rewrites the text with a language model. The dialog transformer is in the
[ovos-openai-plugin](https://github.com/OpenVoiceOS/ovos-openai-plugin) package.
With the OpenAI service, it needs your API key in `key`.
The command selects the prerelease, because the stable release of the package does not accept
`ovos-plugin-manager` 3.

```bash
uv pip install --prerelease=allow ovos-openai-plugin
```

```json
{
  "dialog_transformers": {
    "ovos-dialog-transformer-openai-plugin": {
      "key": "<your API key>",
      "rewrite_prompt": "rewrite the text for a child of five years"
    }
  }
}
```

A TTS transformer has its own section. Use the entry point name of the plugin as the key,
and put the settings of the plugin in the block:

```json
{
  "tts_transformers": {
    "<plugin name>": {}
  }
}
```

The [technical manual](https://openvoiceos.github.io/beta-technical-manual/tts-transformers/) lists TTS transformer plugins.

## Order and behavior

- A plugin with a lower `priority` number runs first.
- An `order` list in a section replaces the priorities. A plugin that is not in the list does not run.
- `"active": false` in a plugin block turns that plugin off.
- TTS transformers get a copy of the audio file, so the cache keeps the original audio.
- Dialog transformers run before the cache, so the cache holds the audio of the new text.

## Server or device

A dialog transformer on the server speaks other text than the client sent. All devices and clients get that change.
To change only one device, run the transformer on that device or on that HiveMind satellite.
Do not enable the same plugin on both sides, because it then runs two times.

---
[← Audio formats](audio-formats.md) · [Home](index.md) · [Next →](ai-agents.md)
