# Dot iMessage

Let your OpenAI Dot send iMessages from your own Mac.

Dot iMessage sends individual iMessages through the Apple Account signed into Messages on **your Mac**. It installs BlueBubbles and a local agent skill. It does not send SMS, RCS, or messages from your Dot's separate texting number.

> **Preview:** Use an attended Mac session. Locked-screen sending, automatic restart after reboot, and skill discovery across every Dot surface aren't verified. No SMS or group messaging.

## Setup

On your Mac with Messages already signed in, clone and review the repo, then run:

```sh
git clone https://github.com/cpheinrich/dot-imessage.git
cd dot-imessage
./setup
```

Setup installs or reuses the pinned, signed BlueBubbles app, installs the local command and skill, and opens a local setup page. It does not launch BlueBubbles until you continue in Terminal. You need macOS admin access for the guarded session and Python 3 (for example, from Xcode Command Line Tools). If `/Applications` isn't writable, install the pinned official app there from Finder first, then rerun setup.

You grant **Full Disk Access** to BlueBubbles, and **Automation → Messages** when macOS asks. Full Disk Access lets BlueBubbles read protected files on your Mac, including your Messages database. Dot iMessage exposes a send command, not message history, and does not open a public endpoint.

Keep the setup Terminal open. From another tab, send a test **to yourself**:

```sh
"$HOME/.local/bin/dot-imessage" doctor
"$HOME/.local/bin/dot-imessage" test
```

Verify that the reference appears in Messages. An API success is acceptance, not proof of delivery. A timeout is ambiguous; check Messages rather than sending again.

Allow your Dot access to this Mac in ChatGPT Desktop if it isn't already connected. In a new local Work/Codex task, ask it to use the **Dot iMessage** skill to send the exact text you give it, from your own account. If your client does not discover the skill automatically, point the local task at `~/.agents/skills/dot-imessage/SKILL.md`. The Mac and signed-in session must remain available.

## Upgrading from Dot Message?

Stop any old guarded session first. If needed, use the old `dot-message cleanup` command before upgrading. Run `./setup` from the new checkout. Once the new command and skill are installed, setup removes the old installer-managed files and leaves BlueBubbles and its settings unchanged.

## Already have BlueBubbles?

Setup detects `/Applications/BlueBubbles.app` and verifies it rather than reinstalling. This preview is pinned to the notarized **1.9.12** release, and won't overwrite an alternate or unsupported installation. For compatible existing configurations, reuse the password and macOS permissions. Quit the running app before starting the guarded session.

The session requires **LAN URL**, port **1234**, no Private API, no auto-start, and no registered clients, webhooks, pending scheduled sends, or Firebase. If your installation already serves another client or uses a tunnel, Dot iMessage leaves it alone and will not start. Don't repurpose that setup unless you intend to change it. This preview doesn't manage multiple BlueBubbles instances.

## Operation

- **Start again:** `"$HOME/.local/bin/dot-imessage" start`. A temporary macOS packet filter blocks non-loopback TCP connections to the BlueBubbles port. Setup skips public proxies and does not change SIP or add a permanent privileged service. The launcher stops if it can't verify its guard; don't change the port, proxy, or PF configuration while it runs.
- **Stop:** press Ctrl-C in the guarded Terminal. If cleanup is interrupted, stop BlueBubbles first, then run `"$HOME/.local/bin/dot-imessage" cleanup` to release only this session's retained rule and PF reference.
- **Remove:** run `./uninstall` from the repo. This leaves BlueBubbles, its settings, and Messages intact. Revoke the app's permissions in System Settings if you no longer use BlueBubbles. App-level FDA and Automation remain macOS decisions, not installer toggles.

For the app download and API, see [BlueBubbles releases](https://github.com/BlueBubblesApp/bluebubbles-server/releases) and [BlueBubbles REST API docs](https://docs.bluebubbles.app/server/developer-guides/rest-api-and-webhooks). For Dot access, see [OpenAI's connected-computer guide](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot). This is an independent project, not an OpenAI or BlueBubbles product.
