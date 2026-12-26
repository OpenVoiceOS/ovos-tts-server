# Configuration

<!-- agent-hint
covers: command line options, mycroft.conf keys, voice and language of a request, and the audio cache
source: ovos_tts_server/__main__.py, ovos_tts_server/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/http-api.md
-->

This page tells you how to start the server and how to configure its plugin.
It also shows which voice and language a request gets.

## Command line

```bash
ovos-tts-server --engine ovos-tts-plugin-espeakng --host 127.0.0.1 --lang pt-PT
```

<!-- check: cli -->
| Option | Default | Effect |
| :--- | :--- | :--- |
| `--engine` | none | The TTS plugin to load. The server cannot start without it. |
| `--port` | `9666` | The port to listen on. |
| `--host` | `0.0.0.0` | The address to listen on. |
| `--cache` | off | Keep the audio files on disk after a restart. |
| `--lang` | none | The language of the plugin. It replaces the `lang` key of the plugin block. |
| `--mcp` | off | Serve MCP at `/mcp`. It needs the `mcp` extra. |

## The plugin block

The server reads the configuration with `ovos-config`, as an OpenVoiceOS device does.
The user file is `~/.config/mycroft/mycroft.conf`, or `$XDG_CONFIG_HOME/mycroft/mycroft.conf`.

```json
{
  "tts": {
    "ovos-tts-plugin-espeakng": {
      "voice": "m1"
    }
  }
}
```

The server gives the plugin the block with the name of `--engine`. The keys in the block belong to the plugin.
The server does not read `tts.module`: only `--engine` selects the plugin.

| Key | Default | Effect |
| :--- | :--- | :--- |
| `tts.<plugin>.lang` | none | The default language of the server. `--lang` replaces it. |
| `tts.<plugin>.voice` | none | Given to the plugin. `GET /status` shows it as `default_voice`. |
| `tts.<plugin>.model` | none | Given to the plugin. `GET /status` shows it as `default_model`. |
| `tts.<plugin>.persist_cache` | set by the server | The server replaces it with the value of `--cache`. |
| `lang` | from `ovos-config` | Used when no `--lang` and no plugin `lang` exist, and the plugin sets no default. |
| `dialog_transformers` | none | See [Transformer pipelines](transformers.md). |
| `tts_transformers` | none | See [Transformer pipelines](transformers.md). |

## Default language

The server takes its default language from the first of these that has a value:

1. `--lang`
2. `tts.<plugin>.lang`
3. the default language that the plugin writes into its block. `ovos-tts-plugin-espeakng` writes `en-us`.
4. the global `lang` key
5. the code `mul`

`GET /status` shows this value as `default_lang`. The `langs` list holds the languages that the plugin reports.
When the plugin reports none, the list holds only the default language.

## Voice and language of a request

The native endpoints pass each extra query parameter to the plugin as a synthesis option.
The compatibility routes change their own parameters into the options `voice` and `lang`.

`ovos-plugin-manager` gives the plugin only the options that its `get_tts` method declares by name.
Other options have no effect.
When a request names no voice, `ovos-plugin-manager` passes the configured voice, or `default`.

Some routes send a value even when the client sends none:

| Route | Value sent |
| :--- | :--- |
| Google Cloud TTS | `lang` is `en-US` |
| Amazon Polly | `voice` is `Joanna` |
| Deepgram Aura | `voice` is `aura-asteria-en` |

Not every plugin accepts these names. See [API compatibility](api-compatibility.md).

## Audio cache

`ovos-plugin-manager` caches the audio of each sentence. A repeated sentence returns the cached file.
By default, the cache key holds only the plugin, voice, language and text.
A request that changes only another synthesis option, for example a speed, then gets the earlier audio.
A plugin can add its own options to the key.

Without `--cache`, the files go to a temporary directory.
With `--cache`, they go to `mycroft/<plugin>/<voice>/<lang>` below the XDG cache directory, `~/.cache` by default.
The server reads those files again after a restart.

`<lang>` is the `lang` of the request when the plugin accepts that option. Otherwise it is the global `lang` key.
`--lang` and `tts.<plugin>.lang` do not change it.
Delete the cache directory when you change one of these two.
If you do not, a repeated sentence can keep the audio of the earlier language.

The `preloaded_cache` key of the plugin block selects another directory. All voices and languages then share that one directory,
and the file name comes only from the text. A repeated sentence can then return the audio of another voice or language.
Use this key only when the server speaks with one voice and one language.

---
[Home](index.md) · [Next →](http-api.md)
