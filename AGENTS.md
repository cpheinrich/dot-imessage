# Agent-driven Mac setup

When the Mac owner gives you [the setup prompt](SETUP_PROMPT.md), drive the setup on their Mac while they watch. Keep them informed at each phase. Explain a permission before asking the owner to approve it. If local computer access is needed for installation, explain that it is temporary and that the finished CLI runs on your managed cloud computer.

1. Check that Messages is signed in and identify “Start new conversations from” in Messages → Settings → iMessage. Do not copy conversation history.
2. Run `./setup` from this repository. In the native setup app, click **Install and verify**. Reuse an official signed BlueBubbles app if one is already installed.
3. Drive the normal BlueBubbles wizard. If Full Disk Access says Fail, use the setup app’s button to open that pane and add/enable BlueBubbles. Explain that this gives BlueBubbles access to protected files, including Messages. The owner must approve the macOS permission change.
4. Choose BlueBubbles's built-in Cloudflare proxy (macOS 15+) and keep its default port unless the existing installation uses another one. Explain that this exposes the password-protected API and message history over HTTPS. Skip Firebase and Private API setup. Let the owner create and save the server password in BlueBubbles; never request or record it in chat. Finish the wizard. Do not change SIP.
5. Click **Check connection** in Dot iMessage Setup. For the self-test, use only the owner’s verified iMessage number. Send once, wait for the result, then ask the owner to confirm the exact reference in Messages. An API timeout is ambiguous; never retry automatically. The owner can confirm delivery even after a timeout.
6. Copy BlueBubbles's current HTTPS URL. Keep BlueBubbles running on the signed-in Mac. The URL can change after a restart.
7. On your **managed cloud computer**, run the repo's remote CLI using [the cloud skill](skill/SKILL.md). A connected Mac named after you is not the managed cloud computer. Pause for the owner to take over and enter the URL and BlueBubbles password privately in its terminal, then run `remote doctor` and read-only chat/message checks. Do not paste the password in chat. After setup, tell the owner they can turn off temporary local access. Do not route Zoe's separate texting service through this installation.

The owner may also need to approve macOS Automation access when BlueBubbles first controls Messages. Handle that prompt when it appears; do not grant broader access than requested.
