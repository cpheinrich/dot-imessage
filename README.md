# Dot iMessage

Let your OpenAI Dot send individual iMessages from the Apple Account signed into Messages on your Mac. It does not send SMS, RCS, group messages, or messages from Dot's separate texting number.

> **Preview:** Use an attended, signed-in Mac session. Locked-screen sending, automatic restart after reboot, and skill discovery across every Dot surface have not been verified.

## Set up on a Mac

The native **Dot iMessage Setup** app walks through installation, sender identity, macOS permissions, the BlueBubbles wizard, a self-test, and Dot connection. It opens the relevant System Settings panes and explains each permission before you grant it. The app must remain open while the bridge runs.

This source preview builds the app locally. It needs macOS 13 or newer, Xcode with Swift, and a signed-in Messages account:

```sh
git clone https://github.com/cpheinrich/dot-imessage.git
cd dot-imessage
./setup
```

`./setup` builds and opens `dist/Dot iMessage Setup.app`. From then on, follow the app. The build is ad hoc signed for local testing; a download for friends needs a Developer ID signature and notarization.

### What the app asks for

- **Messages account:** Check “Start new conversations from” in Messages → Settings → iMessage. This is the identity recipients see.
- **Full Disk Access for BlueBubbles:** macOS protects the Messages database. This broad permission also lets BlueBubbles read other protected files, including Mail and Safari data. The app opens Privacy & Security → Full Disk Access and asks you to add `/Applications/BlueBubbles.app` and turn it on.
- **Administrator authorization:** A temporary packet-filter rule blocks nonlocal connections to BlueBubbles port 1234. The app asks for your macOS password in a system dialog; it never stores it. It removes its rule when the bridge stops. If cleanup is interrupted, the rule remains until you run `dot-imessage cleanup`.
- **Automation → Messages:** Allow BlueBubbles to control Messages when macOS asks. The app provides a button to open this Settings pane again.

In BlueBubbles, use **LAN URL**, port **1234**, and a unique password of at least 20 characters. Skip Firebase, Private API, and start at login. Dot iMessage exposes a send command, not message history, and it does not open a public endpoint.

The self-test sends one iMessage to the number you enter. Confirm its reference in Messages: API acceptance alone is not proof of delivery. A timeout is ambiguous, so do not retry automatically.

## Existing BlueBubbles or Dot Message installation

Setup reuses the pinned, notarized BlueBubbles **1.9.12** app after checking its signature. It will not overwrite an unsupported app. It also checks that an existing configuration has LAN URL, port 1234, no Private API or auto-start, and no registered clients, webhooks, pending scheduled sends, or Firebase. An installation serving another client or tunnel is left alone.

For a previous Dot Message installation, stop its guarded session first. If needed, run the old `dot-message cleanup`. The new installer replaces only installer-managed files and leaves BlueBubbles settings intact.

## Operation

- **Start or restart:** Open Dot iMessage Setup and follow the steps. Keep its window open while Dot sends.
- **Stop:** Click **Stop bridge** or close the setup app. If cleanup is interrupted, stop BlueBubbles first, then run `"$HOME/.local/bin/dot-imessage" cleanup` to release only this session's retained rule and packet-filter reference.
- **Remove:** Run `./uninstall` from the repo. It leaves BlueBubbles, its settings, and Messages intact. Revoke BlueBubbles's permissions in System Settings if you no longer use it.

For the app download and API, see [BlueBubbles releases](https://github.com/BlueBubblesApp/bluebubbles-server/releases) and [BlueBubbles REST API docs](https://docs.bluebubbles.app/server/developer-guides/rest-api-and-webhooks). For Dot access, see [OpenAI's connected-computer guide](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot). This is an independent project, not an OpenAI or BlueBubbles product.
