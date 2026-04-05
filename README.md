# Offline Tutor

An offline-first tutor for Obsidian that builds a local curriculum graph, retrieves from vault content, and routes tutoring requests through a local-first provider stack designed for Gemma 4 style runtimes.

## What is in this repo

- `apps/obsidian-plugin`: Obsidian plugin UI for desktop and Android-compatible mobile flows.
- `services/tutor_service`: local tutor API for indexing, knowledge graph generation, retrieval, and provider orchestration.
- `curriculum/seed-vault`: starter curriculum vault so the tutor has initial material before you import real content.
- `schemas`: shared JSON schema for structured tutor responses.
- `docs`: architecture and platform notes.

## Design goals

- Offline first, with explicit cloud fallback instead of implicit cloud dependence.
- Obsidian as the source-of-truth workspace.
- Local knowledge graph built from notes, metadata, links, and Canvas files.
- Structured tutor responses with citations and auditability.
- Same-machine integration path for desktop today and Android-compatible bridge boundaries for later mobile packaging.

## Quick start

### 1. Run the tutor service

```bash
cd services/tutor_service
uv sync
uv run uvicorn offline_tutor.app:create_app --factory --host 127.0.0.1 --port 8123 --reload
```

To use a real local model through Ollama instead of the heuristic provider:

```bash
ollama serve
ollama pull gemma3:4b

cd services/tutor_service
export OFFLINE_TUTOR_LOCAL_PROVIDER=ollama
export OFFLINE_TUTOR_LOCAL_ENDPOINT=http://127.0.0.1:11434
export OFFLINE_TUTOR_LOCAL_MODEL=gemma3:4b
uv run uvicorn offline_tutor.app:create_app --factory --host 127.0.0.1 --port 8123 --reload
```

### 2. Build the Obsidian plugin

```bash
cd apps/obsidian-plugin
npm install
npm run build
```

Copy `manifest.json`, `main.js`, and `styles.css` if present into your Obsidian plugin folder:

```text
<vault>/.obsidian/plugins/offline-tutor/
```

### 3. Sync the starter curriculum

- Open the starter vault in Obsidian from `curriculum/seed-vault`.
- Enable the `Offline Tutor` plugin.
- Set the tutor service URL to `http://127.0.0.1:8123`.
- Run `Offline Tutor: Sync vault to tutor index`.

### 4. Ask a question

- Open any lesson note.
- Run `Offline Tutor: Ask tutor about current note`.
- The response is written to the configured output folder inside the vault.

## Current implementation status

Implemented:

- Local tutor API with:
  - vault and note syncing,
  - markdown and Canvas parsing,
  - chunking and lexical retrieval,
  - lightweight curriculum knowledge graph generation,
  - structured tutor responses,
  - local-first provider selection with optional cloud fallback.
- Obsidian plugin scaffold with:
  - vault sync,
  - note-aware tutor queries,
  - attachment extraction for the current note,
  - result note generation.
- Starter curriculum vault.

Stubbed behind provider boundaries:

- Direct Gemma 4 LiteRT-LM execution.
- Android companion runtime packaging.
- Local OCR and long-audio preprocessing.

Available now:

- Local Ollama-backed inference through the built-in `ollama` provider.

## Recommended next build steps

1. Replace the heuristic local provider with a real Gemma bridge process.
2. Add an Android companion app that exposes the same localhost HTTP contract.
3. Add embeddings and hybrid retrieval once the seed corpus is replaced with real material.
4. Add parent-facing audit views and safety policies.

## Docs

- [Architecture](docs/architecture.md)
- [MVP Decision Doc](docs/mvp-decision-doc.md)
- [8 GB Device Plan](docs/device-8gb-plan.md)
- [Gemma 4 Integration](docs/gemma4-integration.md)
- [Android Notes](docs/android.md)
