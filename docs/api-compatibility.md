# API compatibility

<!-- agent-hint
covers: each vendor route, its parameters, how they reach the plugin, and client code
source: ovos_tts_server/routers/, test/integration/
generated: no
verify: python3 docs/check_examples.py
see: docs/audio-formats.md
-->

This page lets a client of a cloud TTS service use your server.
Each vendor has its own path prefix, and all prefixes are active at the same time.

The server accepts API keys and authorization headers, and ignores them.
A route also accepts parameters that it cannot use, such as speed or pitch, and ignores them.
The [configuration page](configuration.md#voice-and-language-of-a-request) tells you which options the plugin gets.

The examples use `http://localhost:9666`. Format conversion rules are in [Audio formats](audio-formats.md).

## Routes

<!-- check: routes -->
| Method | Path | Client |
| :--- | :--- | :--- |
| `GET` | `/elevenlabs/v1/voices` | ElevenLabs |
| `GET` | `/elevenlabs/v1/models` | ElevenLabs |
| `POST` | `/elevenlabs/v1/text-to-speech/{voice_id}` | ElevenLabs |
| `WS` | `/elevenlabs/v1/text-to-speech/{voice_id}/stream-input` | ElevenLabs |
| `POST` | `/openai/v1/audio/speech` | OpenAI |
| `GET` | `/coqui/api/tts` | Coqui |
| `POST` | `/google-tts/v1/text:synthesize` | Google Cloud TTS |
| `POST` | `/amazon-polly/v1/speech` | Amazon Polly |
| `GET` | `/amazon-polly/v1/voices` | Amazon Polly |
| `POST` | `/azure-tts/cognitiveservices/v1` | Azure |
| `GET` | `/marytts/locales` | MaryTTS |
| `GET` | `/marytts/voices` | MaryTTS |
| `GET` | `/marytts/process` | MaryTTS |
| `POST` | `/marytts/process` | MaryTTS |
| `GET` | `/locales` | MaryTTS |
| `GET` | `/voices` | MaryTTS |
| `GET` | `/process` | MaryTTS |
| `POST` | `/process` | MaryTTS |
| `POST` | `/cartesia/tts/bytes` | Cartesia |
| `POST` | `/deepgram/v1/speak` | Deepgram Aura |
| `POST` | `/playht/api/v4/sdk-auth` | PlayHT |
| `POST` | `/playht/api/v2/tts/stream` | PlayHT |

An [Azure WebSocket route](#azure-websocket-route) exists in the package. The server does not register it.

## ElevenLabs

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"text": "hello world"}' \
  "http://localhost:9666/elevenlabs/v1/text-to-speech/default?output_format=mp3_44100_128" \
  -o out.mp3
```

The voice id `default` selects the voice of the plugin. Each other id goes to the plugin as `voice`.
An id can contain `/`, for example a Hugging Face repository id.
The route has no `/stream` form: the server reads `{voice_id}/stream` as a voice id.

<!-- check: model elevenlabs.py ElevenLabsTTSRequest -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `text` | required | The text to speak |
| `model_id` | `eleven_monolingual_v1` | Ignored |
| `voice_settings` | none | Ignored. Values outside 0 to 1 give an error. |

The `output_format` query parameter has the default `mp3_44100_128`.

| `output_format` | Audio |
| :--- | :--- |
| `pcm_<rate>` | Mono 16-bit little-endian samples with no header, at the rate in the name |
| `ulaw_<rate>` | G.711 mu-law at the rate in the name |
| `opus_*` | An Ogg file |
| `mp3_*`, `ogg_*`, `flac_*`, `wav_*` | That container. The rate and bit rate in the name have no effect. |
| Any other value | MP3 |

`GET /v1/voices` lists the voices of the plugin. When the plugin lists none, it returns one voice, `default`.
`GET /v1/models` returns one model with the name of the plugin.

The tests use the `elevenlabs` Python package below version 3:

```python
from elevenlabs.client import ElevenLabs

client = ElevenLabs(api_key="ignored", base_url="http://localhost:9666/elevenlabs")
audio = b"".join(client.text_to_speech.convert(voice_id="default", text="hello world"))
```

### WebSocket input stream

The `stream-input` route accepts the query parameters `output_format` and `language_code`.
`language_code` goes to the plugin as `lang`. The client sends JSON text frames:

1. `{"text": " "}` starts the stream.
2. `{"text": "hello "}` adds text. Repeat it for more text.
3. `{"flush": true}` generates the buffered text.
4. `{"text": ""}` generates the rest and ends the stream.

The server answers with frames of this form, and ends with a frame that has `"isFinal": true`:

```json
{"audio": "<base64>", "isFinal": null, "normalizedAlignment": null, "alignment": null}
```

The alignment fields are always `null`.

The realtime client of the SDK always uses `wss`. For a plain `http` server, use the change in
[`examples/elevenlabs_ws_example.py`](../examples/elevenlabs_ws_example.py), or put TLS in front of the server.

## OpenAI

```python
from openai import OpenAI

client = OpenAI(api_key="ignored", base_url="http://localhost:9666/openai/v1")
client.audio.speech.create(model="tts-1", voice="alloy", input="hello world")
```

<!-- check: model openai_tts.py OpenAITTSRequest -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `model` | `tts-1` | Ignored |
| `input` | required | The text to speak, at most 4096 characters |
| `voice` | `alloy` | Ignored. The plugin uses its own voice. |
| `response_format` | `mp3` | The output format |
| `speed` | `1.0` | Ignored. Values outside 0.25 to 4.0 give an error. |

`response_format` `pcm` returns a WAV file.
A client of another OpenAI-compatible server, for example kokoro-fastapi, can use the `/openai` prefix.

## Coqui

```bash
curl "http://localhost:9666/coqui/api/tts?text=hello%20world" -o out.wav
```

<!-- check: query coqui.py coqui_tts -->
| Query parameter | Default | Use |
| :--- | :--- | :--- |
| `text` | required | The text to speak |
| `speaker_id` | none | Goes to the plugin as `voice` |
| `language_id` | none | Goes to the plugin as `lang` |

The route does not convert the audio. It always labels the answer `audio/wav`.

## Google Cloud TTS

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"input": {"text": "hello world"}, "voice": {"languageCode": "en-US"},
       "audioConfig": {"audioEncoding": "LINEAR16"}}' \
  "http://localhost:9666/google-tts/v1/text:synthesize"
```

The answer is JSON: `{"audioContent": "<base64 audio>"}`.

<!-- check: model google_tts.py GoogleTTSInput input. -->
<!-- check: model google_tts.py GoogleTTSVoice voice. -->
<!-- check: model google_tts.py GoogleTTSAudioConfig audioConfig. -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `input.text` | none | The text to speak |
| `input.ssml` | none | SSML to speak. It replaces `input.text`. |
| `voice.languageCode` | `en-US` | Goes to the plugin as `lang` |
| `voice.name` | none | Goes to the plugin as `voice` |
| `voice.ssmlGender` | none | Ignored |
| `audioConfig.audioEncoding` | `MP3` | The output format, see below |
| `audioConfig.speakingRate` | none | Ignored. Values outside 0.25 to 4.0 give an error. |
| `audioConfig.pitch` | none | Ignored. Values outside -20 to 20 give an error. |
| `audioConfig.volumeGainDb` | none | Ignored. Values outside -96 to 16 give an error. |
| `audioConfig.sampleRateHertz` | none | Ignored. A value of 0 or less gives an error. |

<!-- check: map google_tts.py _FMT_MAP -->
| `audioEncoding` | Output |
| :--- | :--- |
| `MP3` | `mp3` |
| `LINEAR16` | `wav` |
| `OGG_OPUS` | `ogg` |
| `MULAW` | `wav` |
| `ALAW` | `wav` |

Each other value gives MP3.

The official `google-cloud-texttospeech` SDK accepts a host name, not a path prefix.
Put a reverse proxy in front that maps `/v1/text:synthesize` to the `/google-tts` path.
[`examples/google_tts_example.py`](../examples/google_tts_example.py) changes the request URL in the SDK instead.

## Amazon Polly

```python
import boto3

polly = boto3.client("polly", endpoint_url="http://localhost:9666/amazon-polly",
                     region_name="us-east-1",
                     aws_access_key_id="ignored", aws_secret_access_key="ignored")
audio = polly.synthesize_speech(Text="hello world", VoiceId="Joanna",
                                OutputFormat="mp3")["AudioStream"].read()
```

<!-- check: model amazon_polly.py PollyRequest -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `Text` | required | The text to speak |
| `VoiceId` | `Joanna` | Goes to the plugin as `voice` |
| `OutputFormat` | `mp3` | The output format, see below |
| `Engine` | none | Ignored |
| `LanguageCode` | none | Goes to the plugin as `lang` |
| `TextType` | `text` | Ignored |
| `SampleRate` | none | Ignored |

<!-- check: map amazon_polly.py _FMT_MAP -->
| `OutputFormat` | Output |
| :--- | :--- |
| `mp3` | `mp3` |
| `ogg_vorbis` | `ogg` |
| `pcm` | `wav` |
| `json` | `mp3` |

<!-- check: map amazon_polly.py _MIME_MAP -->
| `OutputFormat` | Content type of the answer |
| :--- | :--- |
| `mp3` | `audio/mpeg` |
| `ogg_vorbis` | `audio/ogg` |
| `pcm` | `audio/pcm` |
| `json` | `audio/mpeg` |

Each other value gives MP3. `pcm` returns a WAV file with its header.
The content type comes from `OutputFormat`, not from the audio.

### Voice list

`GET /amazon-polly/v1/voices` returns the voices of the plugin. When the plugin lists none, it returns one voice, `default`.

- Each voice has the default language of the server as `LanguageCode`.
- The other languages of the plugin are in `AdditionalLanguageCodes`.
- The `LanguageCode` query parameter filters the list.
- A plugin language with no region, such as `de`, matches a request for `de-DE`.
- `IncludeAdditionalLanguageCodes=true` also searches the additional languages.
- The route ignores `Engine` and `NextToken`.

[ovos-tts-plugin-polly](https://github.com/OpenVoiceOS/ovos-tts-plugin-polly) can use this server.
The test sets `AWS_ENDPOINT_URL_POLLY` to the `/amazon-polly` address.

## Azure

```bash
curl -X POST \
  -H "Content-Type: application/ssml+xml" \
  -H "X-Microsoft-OutputFormat: riff-24khz-16bit-mono-pcm" \
  -d '<speak version="1.0" xml:lang="en-US"><voice name="m1" xml:lang="en-us">hello world</voice></speak>' \
  "http://localhost:9666/azure-tts/cognitiveservices/v1" -o out.wav
```

The body is SSML. The server removes all tags and speaks the text.
The `name` of the first `<voice>` tag goes to the plugin as `voice`.
The `xml:lang` of that same tag goes to the plugin as `lang`. An `xml:lang` on `<speak>` has no effect.

The `X-Microsoft-OutputFormat` header selects the output. The first rule that matches applies:

| Header contains | Output |
| :--- | :--- |
| `mp3`, or no header | MP3 |
| `pcm`, `wav` or `riff` | WAV |
| `ogg` or `opus` | Ogg |
| `alaw` | WAV |
| Any other value | MP3 |

### Azure WebSocket route

The Azure Speech SDK uses a WebSocket, not this REST route. The package holds a WebSocket route for it at
`/azure-tts/cognitiveservices/websocket/v1`. Add it from Python:

```python
import uvicorn

from ovos_tts_server import start_tts_server
from ovos_tts_server.routers.azure_ws import make_azure_ws_router

app, engine = start_tts_server("ovos-tts-plugin-espeakng")
app.include_router(make_azure_ws_router(engine))
uvicorn.run(app, host="127.0.0.1", port=9666)
```

Then point the SDK at it:

```python
import azure.cognitiveservices.speech as speechsdk

config = speechsdk.SpeechConfig(
    endpoint="ws://127.0.0.1:9666/azure-tts/cognitiveservices/websocket/v1",
    subscription="ignored")
synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None)
audio = synthesizer.speak_text_async("hello world").get().audio_data
```

## MaryTTS

```bash
curl http://localhost:9666/marytts/voices
curl -G http://localhost:9666/marytts/process \
  --data-urlencode "INPUT_TEXT=hello world" \
  --data-urlencode "LOCALE=en_US" \
  -o out.wav
```

The same three paths also exist at the server root, for clients that cannot use a prefix.

- `/locales` returns one locale on each line, in the Java form, such as `en_US`.
- `/voices` returns one line for each voice and locale: `<voice> <locale> m <plugin>`.
- `/process` takes its parameters from the query string, for `GET` and for `POST`. It does not read a form body.

<!-- check: model marytts.py MaryTTSInput -->
| Query parameter | Default | Use |
| :--- | :--- | :--- |
| `INPUT_TEXT` | required | The text or SSML to speak |
| `INPUT_TYPE` | `TEXT` | Ignored |
| `LOCALE` | none | Goes to the plugin as `lang` |
| `VOICE` | none | Goes to the plugin as `voice`. Each `_` becomes a space. |
| `OUTPUT_TYPE` | `AUDIO` | Ignored |
| `AUDIO` | `WAVE_FILE` | Ignored |

The server matches `LOCALE` to a plugin language without regard to case, `_` or `-`.
When no language matches, it tries the base language, for example `en`.
When that also fails, the plugin gets the locale as a tag with `-`.
The route does not convert the audio. It always labels the answer `audio/wav`.
A failed synthesis returns status `500` with the reason.

A Home Assistant `marytts` configuration names only the host and port:

```yaml
tts:
  - platform: marytts
    host: localhost
    port: 9666
```

## Cartesia

```python
from cartesia import Cartesia

client = Cartesia(api_key="ignored", base_url="http://localhost:9666/cartesia")
audio = b"".join(client.tts.bytes(
    model_id="sonic-2",
    transcript="hello world",
    voice={"mode": "id", "id": "default"},
    output_format={"container": "wav", "sample_rate": 22050, "encoding": "pcm_s16le"},
))
```

<!-- check: model cartesia.py CartesiaTTSRequest -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `model_id` | `sonic-english` | Ignored |
| `transcript` | required | The text to speak |
| `voice` | none | Its `id` goes to the plugin as `voice`, also the id `default` |
| `output_format` | object | Its `container` selects the output |

<!-- check: model cartesia.py CartesiaOutputFormat output_format. -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `output_format.container` | `wav` | `wav`, `mp3` or `raw`. `raw` returns a WAV file. |
| `output_format.encoding` | none | Ignored |
| `output_format.sample_rate` | none | Ignored. Values outside 8000 to 48000 give an error. |

## Deepgram Aura

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"text": "hello world"}' \
  "http://localhost:9666/deepgram/v1/speak?encoding=linear16" -o out.wav
```

The body holds `text`.

<!-- check: query deepgram_aura.py speak -->
| Query parameter | Default | Use |
| :--- | :--- | :--- |
| `model` | `aura-asteria-en` | Goes to the plugin as `voice` |
| `encoding` | none | The output format, see below |
| `sample_rate` | none | Ignored |

<!-- check: map deepgram_aura.py fmt_map -->
| `encoding` | Output |
| :--- | :--- |
| `linear16` | `wav` |
| `mulaw` | `wav` |
| `mp3` | `mp3` |
| `opus` | `ogg` |
| `flac` | `flac` |

No value, or another value, gives WAV.

The tests use this form of the `deepgram-sdk` package:

```python
from deepgram import DeepgramClient, DeepgramClientEnvironment

base = "http://localhost:9666/deepgram"
env = DeepgramClientEnvironment(base=base, production=base, agent_rest=base,
                                agent="ws://localhost:9666/deepgram")
client = DeepgramClient(api_key="ignored", environment=env)
audio = b"".join(client.speak.v1.audio.generate(
    text="hello world", model="aura-asteria-en", encoding="linear16"))
```

## PlayHT

```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"text": "hello world", "output_format": "wav"}' \
  "http://localhost:9666/playht/api/v2/tts/stream" -o out.wav
```

<!-- check: model playht.py PlayHTTTSRequest -->
| Body field | Default | Use |
| :--- | :--- | :--- |
| `text` | required | A string, or a list of strings that the server joins |
| `voice` | none | Goes to the plugin as `voice` |
| `output_format` | `mp3` | The output format |
| `quality` | none | Ignored |
| `speed` | none | Ignored. Values outside 0.1 to 5.0 give an error. |
| `sample_rate` | none | Ignored. Values outside 8000 to 48000 give an error. |

<!-- check: map playht.py _FORMAT_MAP -->
| `output_format` | Output |
| :--- | :--- |
| `raw` | `pcm` |
| `mulaw` | `wav` |

`pcm` returns a WAV file. Each other value goes to the format converter as it is.

The `pyht` SDK first asks `/sdk-auth` for the stream address, so change only its `api_url`.
Use the `http` protocol: the server has no PlayHT WebSocket.

```python
from pyht import Client, TTSOptions
from pyht.client import Format
from pyht.inference_coordinates import InferenceCoordinatesOptions

client = Client(
    user_id="ignored",
    api_key="ignored",
    auto_connect=False,
    advanced=Client.AdvancedOptions(
        inference_coordinates_options=InferenceCoordinatesOptions(
            api_url="http://localhost:9666/playht/api/v4",
        ),
    ),
)
opts = TTSOptions(voice="default", format=Format.FORMAT_WAV)
audio = b"".join(client.tts("hello world", opts, voice_engine="Play3.0-mini", protocol="http"))
client.close()
```

---
[← HTTP API](http-api.md) · [Home](index.md) · [Next →](audio-formats.md)
