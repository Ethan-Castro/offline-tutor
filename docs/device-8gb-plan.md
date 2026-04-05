# 8 GB Device Plan

## Summary

The shipped product should be a hybrid device experience built on the current tutor service and vault-based retrieval pipeline.

- The backend remains `local tutor service + retrieval/KG + local model provider`.
- Obsidian remains compatible for authoring, advanced editing, and parent/admin review.
- The shipped device opens into a simpler student shell for daily learning.

The target envelope is:

- `8 GB RAM` Android tablets and low-RAM laptops
- `64-128 GB` device storage
- `offline-first` operation with occasional parent-controlled updates
- a `mostly locked` device posture
- reliable support for `Markdown notes + attachments`, `images`, and `short audio`
- a `small-to-medium family vault`

The design rule is simple: treat 8 GB as an appliance constraint and budget RAM, indexing work, and model size intentionally.

## Product shape

### Hybrid shell

The device should not ship as “raw Obsidian everywhere.”

Instead:

- the student lands in a simple launcher or tutor shell,
- Obsidian stays available for structured note work and advanced editing,
- parent and admin flows live in Obsidian or a parent settings surface.

The primary student actions remain:

- open lesson or note
- ask tutor about the current note
- generate a quiz from the current note

Tutor responses remain vault-native artifacts so parent review stays simple and auditable.

## Runtime and memory strategy

The product should default to one validated small local model through Ollama or an equivalent local runner. One default model family should be chosen and frozen per device profile rather than exposing wide runtime variability.

Device behavior should assume:

- one active inference runtime at a time
- capped retrieval and prompt assembly
- capped attachment sizes
- capped note and context sizes
- incremental indexing instead of repeated full rescans

The device is designed for a small-to-medium family vault, not large archival content libraries or heavy background media processing.

Cloud fallback remains opt-in only and is not part of the normal learning flow.

## Input and multimodal envelope

Guaranteed v1 inputs:

- Markdown notes
- linked attachments
- constrained images
- short audio clips

Out of scope for the 8 GB v1 path:

- long audio sessions
- video workflows
- OCR-heavy document ingestion
- continuous media indexing in the background

Multimodal work should stay request-scoped to the current note and explicitly attached assets.

## Device packaging and operational constraints

### Android tablets

- keep the same localhost API contract
- package a same-machine local tutor runtime later behind that contract
- design for thermals, touch UX, foreground execution, and minimal background work

### Low-RAM laptops

- keep the current localhost tutor service shape
- preserve the same command set and stored artifacts
- avoid platform-specific product divergence

### Device control and updates

The shipped device should be mostly locked down:

- constrained app surface
- limited escape paths
- parent-controlled settings access
- parent-controlled app, model, and content updates

Offline updates should be considered a product requirement for:

- model packs
- curriculum/content packs
- app/runtime updates

## Interfaces to preserve

### Product-facing

- `Offline Tutor: Ask tutor about current note`
- `Offline Tutor: Generate quiz from current note`
- parent control of local model settings
- parent control of cloud fallback toggle
- saved tutor response notes with citations, provider, and fallback status

### Technical

- `GET /health`
- `POST /sync`
- `POST /ask`
- Obsidian-compatible vault storage as the source-of-truth content model
- tutor service ownership of indexing, retrieval, KG context, provider selection, and failure handling

## Acceptance envelope

The device plan is only acceptable if all of these remain true on 8 GB hardware:

1. Students can read and edit notes without the device feeling memory-starved.
2. Students can ask tutor questions and receive grounded answers with citations.
3. Students can generate quizzes from the current note.
4. Parents can review saved tutor outputs and provider status.
5. Image prompts and short-audio prompts work within explicit size and time limits.
6. The device remains usable offline.
7. Missing runtime, oversized media, and weak-source cases fail clearly and locally.
8. No critical flow depends on a model that is too large to remain stable within the 8 GB budget.

## Defaults

- shipped-device shell is `hybrid`
- target device classes are `Android tablet + low-RAM laptop`
- storage budget is `64-128 GB`
- connectivity is `offline-first with occasional parent-controlled updates`
- note work means `Markdown notes + attachments`
- guaranteed multimodal scope is `images + short audio`
- local content target is `small-to-medium family vault`
- model choice favors the most capable local model that still fits, not the lowest-latency configuration
