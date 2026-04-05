# Gemma 4 Integration

## Current boundary

The tutor service already has the provider boundary needed for Gemma 4, but this repo does not bundle LiteRT-LM or a native Android runtime. The immediate integration point is `offline_tutor/providers/http_json.py`.

## Expected local bridge contract

The local Gemma bridge should accept:

- `system_prompt`
- `user_prompt`
- `response_schema`
- `images`
- `audio`

And return a JSON object matching `schemas/tutor-response.schema.json`.

## Recommended first real runtime

- Desktop: a small localhost bridge that wraps Gemma 4 E2B and exposes a JSON API.
- Android: a companion app that runs the same contract over `127.0.0.1`.

## Why not couple Gemma directly into the plugin

- Obsidian mobile plugins cannot rely on desktop-only Node APIs.
- Local multimodal inference needs native runtime control and background threading.
- A separate tutor engine keeps the safety, logging, and fallback rules out of the note UI.

## Practical next step

Replace the default local provider with a real bridge by setting:

```bash
export OFFLINE_TUTOR_LOCAL_PROVIDER=http-json
export OFFLINE_TUTOR_LOCAL_ENDPOINT=http://127.0.0.1:11435/generate
```

Then make the bridge return the shared schema.
