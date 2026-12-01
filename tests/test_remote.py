import io
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.parse
from unittest.mock import patch

BIN = Path(__file__).resolve().parents[1] / "bin"
sys.path.insert(0, str(BIN))
spec = importlib.util.spec_from_file_location("remote", BIN / "remote.py")
remote = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remote)


class RemoteClient(unittest.TestCase):
    def test_https_url_has_no_embedded_credentials_or_path(self):
        self.assertEqual(remote.validate_url("https://example.com/"), "https://example.com")
        for value in ("http://example.com", "https://user:pass@example.com",
                      "https://example.com/api", "https://example.com/?guid=secret",
                      "https://example.com:8443"):
            with self.assertRaises(ValueError):
                remote.validate_url(value)

    def test_environment_credentials_must_be_complete(self):
        with patch.dict(remote.os.environ, {"DOT_IMESSAGE_URL": "https://example.com"}, clear=True):
            with self.assertRaises(ValueError):
                remote.credentials()

    def test_request_uses_exact_https_endpoint_and_disables_redirects(self):
        class Reply:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return None

            def read(self, _):
                return b'{"status":200,"data":[]}'

        with patch.object(remote, "credentials", return_value=("https://example.com", "a secret")), \
             patch.object(remote.urllib.request, "build_opener") as build:
            build.return_value.open.return_value = Reply()
            self.assertEqual(remote.request("chat/query", {"limit": 1})["status"], 200)
        self.assertIsInstance(build.call_args.args[0], remote.NoRedirect)
        req = build.return_value.open.call_args.args[0]
        parsed = urllib.parse.urlsplit(req.full_url)
        self.assertEqual((parsed.scheme, parsed.netloc, parsed.path),
                         ("https", "example.com", "/api/v1/chat/query"))
        self.assertEqual(urllib.parse.parse_qs(parsed.query), {"guid": ["a secret"]})

    def test_configure_saves_password_owner_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "remote.json"
            with patch.object(remote, "CONFIG", path), \
                 patch("builtins.input", return_value="https://example.com"), \
                 patch.object(remote.getpass, "getpass", return_value="test-secret"), \
                 patch.object(sys, "stdin") as stdin, \
                 patch.object(sys, "stdout", io.StringIO()):
                stdin.isatty.return_value = True
                remote.configure()
                self.assertEqual(remote.credentials(), ("https://example.com", "test-secret"))
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_configure_requires_private_terminal(self):
        with patch.object(sys, "stdin", io.StringIO()):
            with self.assertRaisesRegex(ValueError, "interactive terminal"):
                remote.configure()

    def run_command(self, argv, body="", fail_send=False):
        def request(path, payload=None):
            if path == "message/text" and fail_send:
                raise TimeoutError()
            return {"status": 200, "data": [{"guid": "test-guid"}]}
        with patch.object(sys, "argv", ["remote"] + argv), \
             patch.object(sys, "stdin", io.StringIO(body)), \
             patch.object(sys, "stdout", io.StringIO()) as stdout, \
             patch.object(sys, "stderr", io.StringIO()), \
             patch.object(remote, "request", side_effect=request) as api:
            code = remote.main()
            output = stdout.getvalue()
        return code, api.call_args_list, output

    def test_reads_only_selected_endpoints(self):
        code, calls, output = self.run_command(["chats", "--limit", "3"])
        self.assertEqual(code, 0)
        self.assertEqual(calls[0].args, ("chat/query", {"limit": 3, "with": ["lastmessage"]}))
        self.assertIn("test-guid", output)
        code, calls, _ = self.run_command(["messages", "--chat", "iMessage;-;+14155550100"])
        self.assertEqual(code, 0)
        self.assertEqual(calls[0].args[0], "message/query")
        self.assertEqual(calls[0].args[1]["chatGuid"], "iMessage;-;+14155550100")

    def test_send_is_one_post_and_timeout_is_ambiguous(self):
        code, calls, _ = self.run_command(
            ["send", "--to", "(415) 555-0100", "--stdin"], "hello\nworld", fail_send=True
        )
        self.assertEqual(code, 2)
        self.assertEqual([call.args[0] for call in calls], ["ping", "message/text"])
        self.assertEqual(calls[1].args[1]["chatGuid"], "iMessage;-;+14155550100")
        self.assertEqual(calls[1].args[1]["message"], "hello\nworld")

    def test_invalid_send_makes_no_request(self):
        code, calls, _ = self.run_command(["send", "--to", "Robbie", "--stdin"], "hi")
        self.assertEqual(code, 1)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
