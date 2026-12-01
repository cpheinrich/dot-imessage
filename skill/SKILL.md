---
name: dot-imessage
description: Send an explicitly authorized one-to-one iMessage from the user's own Mac using Dot iMessage. Use when asked to send from their own iMessage account, not when asked to text from Dot's own number.
---

Run on the connected Mac where Dot iMessage is installed, as the user. This local skill requires Dot's optional computer access, which includes access to local files; BlueBubbles does not avoid that requirement. Do not ask the user to enable computer access as a routine part of setup. This skill does not grant permission to send messages or run privileged commands. Do not enable a tunnel or change permissions.

1. Confirm the user's intended recipient and exact text. Use an independently verified E.164 number; do not guess or discover it by listing chats. If you cannot verify it, ask.
2. Run `"$HOME/.local/bin/dot-imessage" doctor`. If BlueBubbles is not ready, tell the Mac owner to open it and finish setup. Do not run sudo on their behalf.
3. Pass the exact message as UTF-8 on stdin to `"$HOME/.local/bin/dot-imessage" send --to "+15555550100" --stdin` (use the verified number). Pass text as data, never interpolate it into shell code.
4. Report acceptance accurately. It is not delivery confirmation. On timeout or ambiguous send, check the exact conversation through an authorized method or ask the user to check; never automatically retry or switch sender or transport.

Use only for individual iMessage; no bulk sending, SMS fallback, or access to conversation history.
