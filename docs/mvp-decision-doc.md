# MVP Decision Doc

## Problem and target user

This MVP is for a parent setting up a local tutor workflow for a child using a hybrid learning device. The child gets a simpler day-to-day tutor shell, while Obsidian remains available for structured note-taking, advanced editing, and parent/admin review. The parent controls model settings, cloud fallback, and review visibility.

The immediate product problem is not model quality in isolation. It is turning the current prototype into a reliable, offline-first tutoring workflow that a parent can install and trust on a desktop today, while keeping Android-compatible boundaries for later.

### Current state

Working now:

- Obsidian plugin with commands for vault sync, tutor ask, and quiz generation
- Local tutor service on `127.0.0.1:8123`
- Vault sync into a local document store
- Lightweight retrieval and knowledge graph generation
- Ollama-backed `/ask` flow for local inference
- Tutor response notes written back into the vault

Not MVP-ready yet:

- Android localhost runtime packaging
- Child-first UX beyond raw Obsidian workflows
- Strong parent controls and review surfaces
- Robust multimodal pipelines for long audio, video, and OCR-heavy content
- Direct Gemma 4 runtime integration

Keep as-is for MVP:

- Obsidian remains a compatible workspace and admin surface, not the only student shell
- Runtime split remains `Obsidian plugin + local tutor service`
- Localhost HTTP contract remains centered on `/health`, `/sync`, and `/ask`
- Current lightweight KG remains the retrieval explanation layer

## MVP promise

The MVP provides a parent-installable, offline-first tutor system that can:

- sync a vault into a local retrieval index,
- answer a child’s question about the current note using local Ollama inference,
- generate a quiz from the current note,
- include citations in every answer,
- save every tutor response back into the vault for parent review.

The MVP shipping bar is desktop, but the product direction is now a hybrid device path for both Android tablets and low-RAM laptops. Android-native packaging remains post-MVP, while the plugin/service contract stays stable enough to support that path later.

## User stories

Primary user stories:

1. A parent installs the plugin, starts the local tutor service, and enables the tutor for a child’s vault without requiring cloud services.
2. A child opens a lesson or note, asks for an explanation or follow-up grounded in that note, and gets a saved response with citations.
3. A parent reviews what source notes were used, what answer was produced, and which provider generated it.

Explicit non-users for MVP:

- teacher admin workflows
- classroom or school deployment
- multi-child household management

## Must-have features

| Category | Must Have | Nice to Have | Not in MVP |
| --- | --- | --- | --- |
| Core tutor flow | Vault sync into local index; ask tutor about current note; quiz generation from current note | Follow-up prompts optimized for child UX | Study plans; spaced repetition |
| Retrieval and grounding | Source citations in every answer; current lightweight KG for retrieval context | Better ranking and hybrid retrieval | Separate graph database; graph-first student UX |
| Runtime | Local Ollama provider as default; explicit local error when Ollama is unavailable | Parent-selectable local model presets | Direct Gemma 4 / LiteRT integration |
| Review and controls | Parent-visible tutor response logs in the vault; provider and fallback status recorded; cloud fallback toggle | More opinionated parent dashboard summaries | Classroom analytics; multi-vault orchestration |
| Multimodal | Existing current-note attachments may be passed when they fit the current flow | Limited image support if it does not destabilize desktop | Long audio/video workflows; OCR-heavy document ingestion |
| Platform | Desktop shipping path; Android-compatible architecture boundaries retained; hybrid shell direction locked | Android validation against the same API contract | Android localhost runtime packaging as an MVP requirement |

## Non-goals

- fully replacing Obsidian authoring and review workflows in MVP
- shipping a custom Android companion runtime
- building a parent dashboard outside the vault
- making multimodal tutoring a core promise
- supporting background sync, multiple vault orchestration, or classroom-scale management
- replacing Ollama with a different local runtime unless Ollama proves unworkable

## Product rules

### Child-facing actions

Allowed:

- explain the current note
- ask a follow-up question about the current note
- generate a quiz from the current note

Not required in MVP:

- browse the full vault as a discovery UI
- create study plans
- perform open-ended multimodal tutoring beyond the current attachment flow

### Required answer properties

Every tutor response must:

- be grounded in synced vault content
- include citations or source references
- be saved back into the vault as a note artifact
- record the answering provider and fallback status

### Parent controls

The MVP must expose:

- local model settings sufficient to choose the Ollama model path
- a cloud fallback toggle that is off by default
- audit log visibility through saved tutor response notes in the vault

### Failure behavior

- If Ollama is unavailable, the user gets a clear local error.
- If cloud fallback is disabled, the system must not silently route online.
- If no good sources are found, the tutor answers conservatively and says the context is insufficient.

## Frozen interfaces

### Product-facing interfaces

Obsidian commands to preserve:

- `Offline Tutor: Sync vault to tutor index`
- `Offline Tutor: Ask tutor about current note`
- `Offline Tutor: Generate quiz from current note`

Tutor response artifact to preserve:

- a saved vault note containing `summary`, `answer`, `sources`, `follow_up_questions`, `practice_tasks`, `safety_flags`, `provider`, and `fallback_used`

### Technical interfaces

HTTP routes to preserve:

- `GET /health`
- `POST /sync`
- `POST /ask`

Architecture boundaries to preserve:

- Obsidian remains the source-of-truth content workspace
- the tutor service owns retrieval, knowledge graph generation, and provider selection
- local inference remains the default execution path
- the shipped-device direction is hybrid, with a simpler student shell layered over the same backend contract

## Acceptance scenarios

The MVP is acceptable only if these pass:

1. A parent can install the plugin, start the local service, and sync a vault without using cloud services.
2. A child can open a note, ask for an explanation, and receive a saved tutor response with citations.
3. A child can generate a quiz from a note and receive a saved quiz response with citations.
4. A parent can inspect which source notes were used and which provider answered.
5. If Ollama is down, the system fails clearly instead of returning a vague tutor error.
6. If cloud fallback is disabled, no online provider is used.
7. If the note corpus is weak, the tutor says it lacks enough context instead of inventing content.

## Implementation phases

### Phase 1: Stabilize the desktop MVP

- tighten the desktop installation flow and README around Ollama-first setup
- make local error handling and surfaced provider status explicit
- make the saved tutor response note the canonical parent review artifact
- verify tutor ask and quiz flows against the acceptance scenarios

### Phase 2: Productize parent-visible controls

- make model selection and cloud fallback settings clearer in the plugin and service docs
- improve the saved response format so parent review is obvious and consistent
- add conservative handling for weak-source retrieval cases where the tutor should refuse to overstate confidence

### Phase 3: Preserve the Android path without expanding scope

- keep the plugin and HTTP contract stable for future Android localhost packaging
- validate that new desktop decisions do not introduce desktop-only assumptions into the plugin contract
- defer Android-native runtime and packaging work until after the desktop MVP is stable

## Assumptions and defaults

- Workshop format is a single focused solo session.
- This document is the output artifact and should be used as the live build reference.
- Decision style is intentionally opinionated and scope-cutting.
- Desktop is the MVP shipping bar.
- Android remains a compatibility constraint, not a launch requirement.
- the shipped device should be hybrid rather than pure Obsidian, while Obsidian remains compatible for authoring and review.
- Ollama on-device is the primary local model path for MVP.
- Cloud fallback is disabled by default and only enabled by explicit parent choice.
