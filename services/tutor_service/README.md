# Tutor Service

FastAPI service for indexing Obsidian content, building a curriculum knowledge graph, retrieving relevant chunks, and generating structured tutor responses.

## Run

```bash
uv sync --extra dev
uv run uvicorn offline_tutor.app:create_app --factory --host 127.0.0.1 --port 8123 --reload
```

## Environment

```bash
export OFFLINE_TUTOR_LOCAL_PROVIDER=heuristic
export OFFLINE_TUTOR_ALLOW_CLOUD_FALLBACK=false
```

Use Ollama locally:

```bash
export OFFLINE_TUTOR_LOCAL_PROVIDER=ollama
export OFFLINE_TUTOR_LOCAL_ENDPOINT=http://127.0.0.1:11434
export OFFLINE_TUTOR_LOCAL_MODEL=gemma3:4b
```

Optional custom local bridge:

```bash
export OFFLINE_TUTOR_LOCAL_PROVIDER=http-json
export OFFLINE_TUTOR_LOCAL_ENDPOINT=http://127.0.0.1:11435/generate
```
