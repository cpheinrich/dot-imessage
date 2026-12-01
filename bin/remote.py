"""Cloud-side BlueBubbles client. No access to the user's Mac is needed."""

import argparse
import getpass
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

from client import NoRedirect, validate


CONFIG = Path.home() / ".config/dot-imessage/remote.json"
MAX_RESPONSE = 2_000_000


def validate_url(value):
    parsed = urllib.parse.urlsplit(value.strip())
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment
            or parsed.port not in (None, 443)):
        raise ValueError("Use only the HTTPS server URL from BlueBubbles, without a path or password.")
    return "https://" + parsed.netloc.rstrip("/")


def credentials():
    url = os.environ.get("DOT_IMESSAGE_URL")
    password = os.environ.get("DOT_IMESSAGE_PASSWORD")
    if url is not None or password is not None:
        if not url or not password:
            raise ValueError("Set both DOT_IMESSAGE_URL and DOT_IMESSAGE_PASSWORD.")
        return validate_url(url), password
    if CONFIG.is_symlink() or not CONFIG.is_file() or CONFIG.stat().st_mode & 0o077:
        raise ValueError("Run 'dot-imessage remote configure' on Dot's cloud computer first.")
    with CONFIG.open(encoding="utf-8") as stream:
        saved = json.load(stream)
    if not isinstance(saved, dict) or not saved.get("password"):
        raise ValueError("Remote configuration is incomplete.")
    return validate_url(saved.get("url", "")), saved["password"]


def configure():
    if not sys.stdin.isatty():
        raise ValueError("Run configure in an interactive terminal so the password is not captured in a task log.")
    url = validate_url(input("BlueBubbles HTTPS server URL: "))
    password = getpass.getpass("BlueBubbles server password: ")
    if not password:
        raise ValueError("The BlueBubbles server password is required.")
    save_credentials(url, password)
    print("Saved for this cloud computer. No local Mac access was enabled.")


def save_credentials(url, password):
    url = validate_url(url)
    if not password:
        raise ValueError("The BlueBubbles server password is required.")
    CONFIG.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if CONFIG.parent.is_symlink() or CONFIG.is_symlink():
        raise ValueError("Refusing a symlinked remote configuration.")
    os.chmod(CONFIG.parent, 0o700)
    temporary = CONFIG.with_name(CONFIG.name + ".tmp-" + uuid.uuid4().hex)
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    os.fchmod(descriptor, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump({"url": url, "password": password}, stream)
        os.replace(temporary, CONFIG)
    finally:
        temporary.unlink(missing_ok=True)


def request(path, payload=None):
    base, password = credentials()
    url = base + "/api/v1/" + path + "?" + urllib.parse.urlencode({"guid": password})
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(req, timeout=180 if path == "message/text" else 15) as response:
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise ValueError("BlueBubbles returned too much data. Use a smaller limit.")
    result = json.loads(raw)
    if not isinstance(result, dict) or result.get("status") != 200:
        raise ValueError("BlueBubbles did not return success.")
    return result


def main():
    parser = argparse.ArgumentParser(prog="dot-imessage remote")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("configure")
    sub.add_parser("doctor")
    chats = sub.add_parser("chats")
    chats.add_argument("--limit", type=int, default=10)
    messages = sub.add_parser("messages")
    messages.add_argument("--chat", required=True, help="Exact chat GUID from the chats command")
    messages.add_argument("--limit", type=int, default=20)
    send = sub.add_parser("send")
    send.add_argument("--to", required=True, help="One-to-one iMessage phone number")
    send.add_argument("--stdin", action="store_true", required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "configure":
            configure()
            return 0
        if args.cmd == "doctor":
            request("ping")
            print("Authenticated HTTPS BlueBubbles API reachable; no message sent.")
            return 0
        if args.cmd in ("chats", "messages"):
            if not 1 <= args.limit <= 50:
                raise ValueError("Limit must be 1–50.")
            if args.cmd == "chats":
                result = request("chat/query", {"limit": args.limit, "with": ["lastmessage"]})
            else:
                if not args.chat.strip() or len(args.chat) > 300:
                    raise ValueError("Use an exact chat GUID from the chats command.")
                result = request("message/query", {
                    "chatGuid": args.chat, "limit": args.limit, "sort": "DESC"
                })
            print(json.dumps(result.get("data", []), ensure_ascii=False))
            return 0
        body = sys.stdin.read(4001)
        guid = validate(args.to, body)
        request("ping")
    except (ValueError, OSError, json.JSONDecodeError, KeyError, TypeError):
        print("Remote configuration or BlueBubbles API is unavailable. Check the HTTPS URL, password, and BlueBubbles server.", file=sys.stderr)
        return 1
    except urllib.error.URLError:
        print("Could not reach the BlueBubbles HTTPS server.", file=sys.stderr)
        return 1

    # One send attempt. Any network/API failure after this point is ambiguous.
    try:
        request("message/text", {
            "chatGuid": guid, "message": body, "tempGuid": "temp-" + str(uuid.uuid4()),
            "method": "apple-script",
        })
    except (ValueError, OSError, urllib.error.URLError, json.JSONDecodeError):
        print("Send outcome uncertain. Check the conversation; do not retry automatically.", file=sys.stderr)
        return 2
    print("BlueBubbles accepted the send. Check the conversation for delivery.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
