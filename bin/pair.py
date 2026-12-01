"""One-time encrypted handoff from a BlueBubbles Mac to Dot's cloud computer."""

import argparse
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import client
import remote


KEY = Path.home() / ".config/dot-imessage/pair-private.pem"
MAX_B64 = 4096


def openssl(*args, data=None):
    try:
        result = subprocess.run(["openssl", *args], input=data, capture_output=True,
                                timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError("OpenSSL is unavailable for encrypted pairing.") from error
    if result.returncode:
        raise ValueError("Encrypted pairing failed. No password was printed.")
    return result.stdout


def decode(value):
    if len(value) > MAX_B64:
        raise ValueError("Pairing input is too large.")
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as error:
        raise ValueError("Pairing input is not valid base64.") from error


def init():
    if KEY.parent.is_symlink() or KEY.is_symlink():
        raise ValueError("Refusing a symlinked pairing location.")
    KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(KEY.parent, 0o700)
    private = openssl("genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:3072")
    descriptor, temporary = tempfile.mkstemp(dir=KEY.parent, prefix="pair-", suffix=".pem")
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(private)
        public = openssl("pkey", "-in", temporary, "-pubout", "-outform", "DER")
        os.replace(temporary, KEY)
    finally:
        Path(temporary).unlink(missing_ok=True)
    print("Public key (safe to give the Mac agent):")
    print(base64.b64encode(public).decode("ascii"))
    print("SHA-256 fingerprint:", hashlib.sha256(public).hexdigest())


def export(public_key):
    if sys.platform != "darwin":
        raise ValueError("Run pair export on the BlueBubbles Mac.")
    public = decode(public_key)
    if len(public) < 300 or len(public) > 1024:
        raise ValueError("Unexpected public-key size.")
    password, _ = client.server_credentials()
    descriptor, name = tempfile.mkstemp(prefix="dot-imessage-public-", suffix=".der")
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(public)
        cipher = openssl("pkeyutl", "-encrypt", "-pubin", "-keyform", "DER",
                         "-inkey", name, "-pkeyopt", "rsa_padding_mode:oaep",
                         "-pkeyopt", "rsa_oaep_md:sha256", data=password.encode("utf-8"))
    finally:
        Path(name).unlink(missing_ok=True)
    print("Encrypted password (safe to give the cloud agent):")
    print(base64.b64encode(cipher).decode("ascii"))


def import_pair(url, ciphertext):
    url = remote.validate_url(url)
    if KEY.is_symlink() or not KEY.is_file() or KEY.stat().st_mode & 0o077:
        raise ValueError("Run pair init on this cloud computer first.")
    cipher = decode(ciphertext)
    password = openssl("pkeyutl", "-decrypt", "-inkey", str(KEY),
                       "-pkeyopt", "rsa_padding_mode:oaep",
                       "-pkeyopt", "rsa_oaep_md:sha256", data=cipher).decode("utf-8")
    remote.save_credentials(url, password)
    KEY.unlink()
    print("Encrypted pairing complete. Run 'dot-imessage remote doctor'.")


def main():
    parser = argparse.ArgumentParser(prog="dot-imessage pair")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    export_cmd = commands.add_parser("export")
    export_cmd.add_argument("--public-key", required=True)
    import_cmd = commands.add_parser("import")
    import_cmd.add_argument("--url", required=True)
    import_cmd.add_argument("--ciphertext", required=True)
    args = parser.parse_args()
    try:
        if args.command == "init":
            init()
        elif args.command == "export":
            export(args.public_key)
        else:
            import_pair(args.url, args.ciphertext)
    except (ValueError, OSError) as error:
        print(str(error) if isinstance(error, ValueError) else "Pairing unavailable.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
