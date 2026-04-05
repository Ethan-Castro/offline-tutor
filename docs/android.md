# Android Notes

## What already works

- The Obsidian plugin uses `requestUrl`, which works on mobile.
- Vault sync is content-based, so the service does not need raw filesystem access to every note.
- Current-note attachments are sent inline in tutor requests, which avoids mobile path assumptions.
- The existing localhost API split keeps Android-compatible boundaries even if the shipped device uses a simpler student shell.

## What still needs packaging

- A same-machine Android tutor runtime that listens on localhost.
- A validated local model/runtime profile that fits an 8 GB device budget.
- Short-audio and constrained-image flows that stay within memory and thermal limits.
- Optional OCR and long-audio helpers only after the core 8 GB flows are stable.

## Interim path

For development, use the desktop stack first:

1. Build and validate the plugin contract.
2. Validate the tutor response schema, retrieval, and KG flows.
3. Keep the HTTP API stable.
4. Design the shipped-device experience as a hybrid shell instead of assuming raw Obsidian is the only mobile UX.
5. Swap the Python desktop service for an Android companion app later without changing the plugin contract.

## Non-goals in this scaffold

- No background Android service implementation yet.
- No Play Store packaging.
- No mobile device management or kiosk mode implementation in this repo.
- No promise of long audio, video, or OCR-heavy pipelines on 8 GB hardware.
