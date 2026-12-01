# Dot iMessage

Let your OpenAI Dot send individual iMessages from the Apple Account signed into Messages on your Mac. It does not send SMS, RCS, group messages, or messages from Dot's separate texting number.

> **Preview:** Use an attended, signed-in Mac session. Locked-screen sending, automatic restart after reboot, and skill discovery across every Dot surface have not been verified.

**Dot access:** This preview's local skill requires granting Dot access to your Mac, including its files. BlueBubbles alone does not connect Dot to the Mac. If you do not want that broad access, leave it off; the BlueBubbles installation and self-test can still be completed, but sending from Dot requires a separate, narrower remote integration.

## Set up on a Mac

The native **Dot iMessage Setup** app installs BlueBubbles, opens the relevant macOS permission pane, guides you through the standard BlueBubbles wizard, and sends a self-test. An agent can drive the screens while the Mac owner handles password entry and macOS consent prompts; see [AGENTS.md](AGENTS.md).

This source preview builds the app locally. It needs macOS 13 or newer, Xcode with Swift, and a signed-in Messages account:

```sh
git clone https://github.com/cpheinrich/dot-imessage.git
cd dot-imessage
./setup
```

`./setup` builds and opens `dist/Dot iMessage Setup.app`. From then on, follow the app. The build is ad hoc signed for local testing; a download for friends needs a Developer ID signature and notarization.

### What the app asks for

- **Messages account:** Check “Start new conversations from” in Messages → Settings → iMessage. The setup app does not require a separate confirmation click.
- **Full Disk Access for BlueBubbles:** macOS protects the Messages database. This broad permission also lets BlueBubbles read other protected files, including Mail and Safari data. The app opens Privacy & Security → Full Disk Access and asks you to add `/Applications/BlueBubbles.app` and turn it on.
- **Automation → Messages:** Allow BlueBubbles to control Messages when macOS asks. The app provides a button to open this Settings pane again.

In BlueBubbles, use **LAN URL** and a unique server password. Click the small **Save password** button beside the field before continuing. Skip optional Firebase and Private API setup. The LAN URL can make BlueBubbles reachable from other devices on your local network; the server password protects it. Dot iMessage connects through `127.0.0.1` on this Mac using BlueBubbles's configured port and exposes a send command, not message history.

The self-test sends one iMessage to the number you enter. A 10-digit US number is automatically prefixed with +1; other countries require + and a country code. Confirm its reference in Messages: API acceptance alone is not proof of delivery. A timeout is ambiguous, so do not retry automatically. If the message arrived despite a timeout, you can confirm it and continue.

## Existing BlueBubbles or Dot Message installation

Setup downloads the pinned, verified BlueBubbles **1.9.12** release when needed. It reuses an existing official signed BlueBubbles app in `/Applications` or `~/Applications` without requiring that exact version, and does not change its configuration.

The installer leaves any previous Dot Message installation alone.

## Operation

- **Start or restart:** Open BlueBubbles. It can keep running after you close Dot iMessage Setup.
- **Stop:** Quit BlueBubbles.
- **Remove:** Run `./uninstall` from the repo. It leaves BlueBubbles, its settings, and Messages intact. Revoke BlueBubbles's permissions in System Settings if you no longer use it.

For the app download and API, see [BlueBubbles releases](https://github.com/BlueBubblesApp/bluebubbles-server/releases) and [BlueBubbles REST API docs](https://docs.bluebubbles.app/server/developer-guides/rest-api-and-webhooks). For Dot access, see [OpenAI's connected-computer guide](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot). This is an independent project, not an OpenAI or BlueBubbles product.
