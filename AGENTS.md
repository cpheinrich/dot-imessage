# Agent-driven Mac setup

When the Mac owner asks you to install Dot iMessage, drive the setup on their Mac while they watch:

1. Check that Messages is signed in and identify “Start new conversations from” in Messages → Settings → iMessage. Do not copy conversation history.
2. Run `./setup` from this repository. In the native setup app, click **Install and verify**. Reuse an official signed BlueBubbles app if one is already installed.
3. Drive the normal BlueBubbles wizard. If Full Disk Access says Fail, use the setup app’s button to open that pane and add/enable BlueBubbles. Explain that this gives BlueBubbles access to protected files, including Messages. The owner must approve the macOS permission change.
4. Choose LAN URL and keep BlueBubbles's default port unless the existing installation uses another one. Skip optional Firebase and Private API setup. Let the owner create and save the BlueBubbles server password in its window; never request or record it in chat. Finish the wizard. Do not change SIP.
5. Click **Check connection** in Dot iMessage Setup. For the self-test, use only the owner’s verified iMessage number. Send once, wait for the result, then ask the owner to confirm the exact reference in Messages. An API timeout is ambiguous; never retry automatically. The owner can confirm delivery even after a timeout.
6. For remote use, explain that switching BlueBubbles's proxy to Cloudflare exposes its password-protected API and message history over HTTPS. When the owner chooses this route, switch the proxy in BlueBubbles and copy its current HTTPS URL. Keep BlueBubbles running on the signed-in Mac. The URL can change after a restart.
7. Ask Dot to run the repo's remote CLI on its cloud computer using [the cloud skill](skill/SKILL.md). Let the owner enter the URL and BlueBubbles password privately in that computer, then run `remote doctor` and read-only chat/message checks. Do not paste the password in chat. Dot's local computer access stays off. Do not route Zoe's separate texting service through this installation.

The owner may also need to approve macOS Automation access when BlueBubbles first controls Messages. Handle that prompt when it appears; do not grant broader access than requested.
