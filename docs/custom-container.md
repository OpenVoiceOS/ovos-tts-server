# Docker

<!-- agent-hint
covers: the Dockerfile and compose file of the repository, and an image with another plugin
source: Dockerfile, docker-compose.yml, config/mycroft.conf
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md
-->

This page shows how to run the server in a container, with the plugin that you want.

## The compose file

Run this in a clone of the repository:

```bash
docker compose up --build --wait
curl "http://localhost:8080/v2/synthesize?utterance=hello" -o hello.wav
```

The compose file builds the image from the `Dockerfile` and gives it the tag `ghcr.io/openvoiceos/ovos-tts-server:dev`.
No workflow in the repository publishes that image.
It maps host port `8080` to port `9666`, and mounts `./config` as the configuration directory.

The container loads `ovos-tts-plugin-server`, which is a client of another TTS server.
The file `config/mycroft.conf` names no `host`, so **the container sends your text to public OpenVoiceOS servers**.
To use your own server, add `host` to the `ovos-tts-plugin-server` block in that file.

## The Dockerfile

The image installs `ovos-tts-server[audio]` and `ovos-tts-plugin-server` from PyPI. It does not copy the clone.
The install command selects stable releases, so the image lacks the parts that only a prerelease has.

The entry point sets `--host` and `--port`, but no `--engine`. Give the engine after the image name:

```bash
docker build -t ovos-tts-server .
docker run -p 8080:9666 ovos-tts-server --engine ovos-tts-plugin-server
```

## An image with another plugin

Build the base image as above. Then make a second `Dockerfile` in another directory:

```dockerfile
FROM ovos-tts-server

RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng
RUN pip install --no-cache-dir --pre --upgrade "ovos-tts-server[audio,mcp]" ovos-tts-plugin-espeakng

CMD ["--engine", "ovos-tts-plugin-espeakng"]
```

`--pre` selects the prerelease of the server, which has the parts that these pages describe.
The `mcp` extra lets you add `--mcp` to the command.

```bash
docker build -t ovos-tts-espeakng .
docker run -p 8080:9666 ovos-tts-espeakng
```

To keep the audio cache, add `--cache` to the command and mount a volume at `/root/.cache`.

---
[← Python use](python.md) · [Home](index.md)
