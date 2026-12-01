"""Local BlueBubbles client. Never list chats or retry sends."""
import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

HOME = Path.home()
CONFIG = HOME / "Library/Application Support/bluebubbles-server/config.db"
BLUEBUBBLES = {
    "/Applications/BlueBubbles.app/Contents/MacOS/BlueBubbles",
    str(HOME / "Applications/BlueBubbles.app/Contents/MacOS/BlueBubbles"),
}
NUMBER = re.compile(r"\+[1-9][0-9]{6,14}\Z")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def validate(number, body):
    if not NUMBER.fullmatch(number):
        raise ValueError("Use an explicit international phone number, e.g. +15555550100.")
    if not body.strip() or len(body) > 4000:
        raise ValueError("Message must contain 1–4,000 characters.")
    return "iMessage;-;" + number


def server_credentials():
    with sqlite3.connect(CONFIG.as_uri() + "?mode=ro", uri=True) as db:
        cfg = dict(db.execute(
            "SELECT name,value FROM config WHERE name IN "
            "('password','socket_port','tutorial_is_done')"
        ))
    try:
        port = int(cfg.get("socket_port", ""))
    except (ValueError, TypeError):
        raise ValueError("Choose a valid BlueBubbles server port.") from None
    if not 1 <= port <= 65535 or cfg.get("tutorial_is_done") != "1" or not cfg.get("password"):
        raise ValueError("Finish BlueBubbles setup and save its server password.")
    listener = subprocess.run(
        ["/usr/sbin/lsof", f"-tiTCP:{port}", "-sTCP:LISTEN"],
        capture_output=True, text=True, check=False,
    )
    pids = set(listener.stdout.split())
    if len(pids) != 1:
        raise ValueError("Open BlueBubbles on this Mac and finish its setup first.")
    process = subprocess.run(
        ["/bin/ps", "-p", next(iter(pids)), "-o", "comm="],
        capture_output=True, text=True, check=False,
    )
    if process.stdout.strip() not in BLUEBUBBLES:
        raise ValueError("The configured port is not served by the installed BlueBubbles app.")
    return cfg["password"], port


def request(path, key, port, payload=None):
    url = f"http://127.0.0.1:{port}/api/v1" + path + "?" + urllib.parse.urlencode({"guid": key})
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=180 if data else 4) as result:
        body = json.load(result)
        if body.get("status") != 200:
            raise ValueError("BlueBubbles did not return success.")
        return body


def main():
    parser = argparse.ArgumentParser(prog="dot-imessage")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    send = sub.add_parser("send")
    send.add_argument("--to", required=True)
    send.add_argument("--stdin", action="store_true", required=True, help="Read the exact message body from stdin")
    test = sub.add_parser("test")
    test.add_argument("--to", help="Your own iMessage number in international format")
    a = parser.parse_args()
    try:
        if a.cmd != "doctor":
            number = a.to
            if a.cmd == "test":
                if not number:
                    if not sys.stdin.isatty():
                        raise ValueError("Provide your own number with --to.")
                    number = input("Your own iMessage number (e.g. +15555550100): ").strip()
                ref = uuid.uuid4().hex[:8]
                text = f"Dot iMessage self-test. If you can read this in Messages, it worked. Ref {ref}."
                print(f"Self-test reference: {ref}", flush=True)
            else:
                text = sys.stdin.read(4001)
            guid = validate(number, text)
        key, port = server_credentials()
        request("/ping", key, port)
    except (ValueError, OSError, sqlite3.Error) as e:
        # Never print URL or response data, which could expose credentials.
        print(str(e) if isinstance(e, ValueError) else
              "The local API is unavailable. Check that BlueBubbles is open and configured.", file=sys.stderr)
        return 1
    if a.cmd == "doctor":
        print("Authenticated loopback API reachable; no message sent.")
        return 0

    # Exactly one POST. A timeout or API error can still produce an outgoing message.
    try:
        request("/message/text", key, port, {
            "chatGuid": guid, "message": text, "tempGuid": "temp-" + str(uuid.uuid4()),
            "method": "apple-script",
        })
    except (ValueError, OSError):
        print("Send outcome uncertain. Check the exact conversation in Messages; do not retry automatically.", file=sys.stderr)
        return 2
    print("BlueBubbles accepted the send. Check Messages for delivery.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
