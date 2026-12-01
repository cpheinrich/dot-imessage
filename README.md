# Dot iMessage

Let your OpenAI Dot read conversations and send individual iMessages from the Apple Account signed into Messages on your Mac. It does not send SMS, RCS, group messages, or messages from Dot's separate texting number.

> **Preview:** Use a signed-in Mac session. Locked-screen sending, automatic restart after reboot, and remote use from Dot's cloud computer have not yet been verified end to end.

## Give this to your Dot

Send this one prompt to your Dot, then let it drive the setup while you watch:

> Please set up [Dot iMessage](https://github.com/cpheinrich/dot-imessage) on my Mac. Read [SETUP_PROMPT.md](https://github.com/cpheinrich/dot-imessage/blob/main/SETUP_PROMPT.md) and follow it. Keep me informed, explain each permission before I approve it, and pause when I need to enter a password or confirm a self-test. Use your managed cloud computer for ongoing iMessage access.

Driving the Mac during installation requires temporary local computer access for Dot. You can turn that access off after setup; ongoing reading and sending use BlueBubbles's HTTPS API from Dot's managed cloud computer. BlueBubbles itself needs macOS Full Disk Access. Its server password grants access to the full BlueBubbles API and message history, not just the commands in this repo.

## Set up on a Mac

The native **Dot iMessage Setup** app installs BlueBubbles, opens the relevant macOS permission pane, guides the standard BlueBubbles wizard, and sends a self-test. Your Dot drives the screens while you handle password entry and macOS consent prompts; see [SETUP_PROMPT.md](SETUP_PROMPT.md).

This source preview builds the app locally. The Cloudflare setup needs macOS 15 or newer, Xcode with Swift, and a signed-in Messages account:

```sh
git clone https://github.com/cpheinrich/dot-imessage.git
cd dot-imessage
./setup
```

`./setup` builds and opens `dist/Dot iMessage Setup.app`. From then on, follow the app. The build is ad hoc signed for local testing; a download for friends needs a Developer ID signature and notarization.

### What the app asks for

- **Messages account:** Check “Start new conversations from” in Messages → Settings → iMessage. The setup app does not require a separate confirmation click.
- **Full Disk Access for BlueBubbles:** macOS protects the Messages database. This broad permission also lets BlueBubbles read other protected files, including Mail and Safari data. The app opens Privacy & Security → Full Disk Access and asks you to add `/Applications/BlueBubbles.app` and turn it on.
- **Automation → Messages:** Allow BlueBubbles to control Messages when macOS asks during the self-test.

In BlueBubbles, choose its built-in **Cloudflare** proxy (macOS 15+) and set a unique server password. Click the small **Save password** button beside the field before continuing. Skip Firebase and Private API setup. Cloudflare makes the password-protected API and message history reachable over HTTPS. The setup app's self-test still connects through `127.0.0.1` using BlueBubbles's configured port.

The self-test sends one iMessage to the number you enter. A 10-digit US number is automatically prefixed with +1; other countries require + and a country code. Confirm its reference in Messages: API acceptance alone is not proof of delivery. A timeout is ambiguous, so do not retry automatically. If the message arrived despite a timeout, you can confirm it and continue.

## Connect Dot through the API

After the self-test, copy the HTTPS server URL shown in BlueBubbles. BlueBubbles must stay running on the signed-in Mac. Its temporary Cloudflare URL can change after a server restart; update Dot's configuration when it does. A stable, production connection needs a persistent HTTPS hostname.

Ask Dot to use [the cloud skill](skill/SKILL.md) on its **managed cloud computer**. On that computer, clone this repository and run:

```sh
./bin/dot-imessage pair init
# On the Mac: ./bin/dot-imessage pair export --public-key KEY
./bin/dot-imessage pair import --url HTTPS_URL --ciphertext CIPHERTEXT
./bin/dot-imessage remote doctor
./bin/dot-imessage remote chats --limit 10
./bin/dot-imessage remote messages --chat 'EXACT_CHAT_GUID' --limit 20
```

Pairing generates a one-time key on Dot's cloud computer. The Mac encrypts the BlueBubbles password with its public key; Dot imports only the ciphertext, stores the decrypted credential with owner-only file permissions, and deletes the one-time private key. Dot can pass the public key and ciphertext between computers without exposing the password in chat. Dot's cloud computer needs outbound HTTPS network access. The CLI also supports a single one-to-one text send with `remote send --to NUMBER --stdin`; it never retries after an ambiguous result.

This route does not require a logged-in web client. It does give Dot's cloud computer access to the full BlueBubbles API credential. The CLI only uses the connection check, chat/message queries, and one-to-one text sending. Neither the installer nor the CLI grants Dot access to other files on the Mac.

## Existing BlueBubbles or Dot Message installation

Setup downloads the pinned, verified BlueBubbles **1.9.12** release when needed. It reuses an existing official signed BlueBubbles app in `/Applications` or `~/Applications` without requiring that exact version, and does not change its configuration.

The installer leaves any previous Dot Message installation alone.
When upgrading from this repo's earlier local-skill preview, setup removes its unchanged managed local skill. It does not alter a skill you edited yourself.

## Operation

- **Start or restart:** Open BlueBubbles. It can keep running after you close Dot iMessage Setup.
- **Stop:** Quit BlueBubbles.
- **Remove:** Run `./uninstall` from the repo. It leaves BlueBubbles, its settings, and Messages intact. Revoke BlueBubbles's permissions in System Settings if you no longer use it. Remove `~/.config/dot-imessage/remote.json` from Dot's cloud computer to revoke its stored credential, and change the BlueBubbles password to invalidate existing copies.

For the app download and API, see [BlueBubbles releases](https://github.com/BlueBubblesApp/bluebubbles-server/releases) and [BlueBubbles REST API docs](https://docs.bluebubbles.app/server/developer-guides/rest-api-and-webhooks). For Dot's cloud computer and network controls, see [OpenAI's Dot guide](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot) and [workspace controls](https://help.openai.com/en/articles/20001554-managing-dots-in-chatgpt-workspaces). This is an independent project, not an OpenAI or BlueBubbles product.
