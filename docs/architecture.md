# Architecture

## Core shape

The system is split into two runtime surfaces:

1. `Obsidian plugin`
   - runs inside Obsidian on desktop and mobile,
   - reads notes, current selections, linked attachments, and vault metadata,
   - calls a local tutor API with `requestUrl`,
   - writes structured tutor outputs back into the vault.

2. `Tutor service`
   - owns indexing, knowledge graph construction, retrieval, and provider orchestration,
   - stores an internal copy of indexed note content so it does not depend on direct vault filesystem access,
   - exposes a stable localhost HTTP API that can be served by Python on desktop and later mirrored by an Android companion runtime.

## Data flow

```text
Obsidian note selection / vault sync
  -> tutor service document store
  -> chunking + lexical retrieval
  -> curriculum graph generation
  -> local provider prompt assembly
  -> structured tutor response
  -> new tutor note written back into the vault
```

## Why this split

- Desktop works immediately with a Python localhost service.
- Mobile stays viable because the plugin speaks HTTP only and does not require Node-only capabilities.
- The tutor service can switch between:
  - a heuristic local provider for development,
  - a Gemma bridge on the same device,
  - a cloud provider only when explicitly allowed.

## Knowledge graph model

The current graph is lightweight on purpose:

- Note nodes
- Canvas nodes
- Concept nodes from frontmatter
- Tag nodes from frontmatter and inline tags
- Attachment nodes from note embeds
- Directed edges for:
  - wiki links,
  - prerequisites,
  - subject membership,
  - note-to-concept,
  - note-to-tag,
  - canvas relationships,
  - note-to-attachment

This is enough to support curriculum navigation, retrieval explanation, and study-plan generation before adding a heavier graph database.

## Response contract

Every tutoring response returns:

- `summary`
- `answer_markdown`
- `sources`
- `follow_up_questions`
- `practice_tasks`
- `safety_flags`
- `provider`
- `fallback_used`

The plugin treats the returned markdown as the student-visible artifact. The rest of the payload is preserved for auditability and future parent-facing views.
