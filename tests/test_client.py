import io
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("client", Path(__file__).resolve().parents[1] / "bin/client.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


class Sending(unittest.TestCase):
    def test_refuses_unrelated_listener_before_reading_password(self):
        class Result:
            def __init__(self, stdout):
                self.stdout = stdout

        with patch.object(client.subprocess, "run", side_effect=[Result("123\n"), Result("/usr/bin/python3\n")]), \
             patch.object(client.sqlite3, "connect") as database:
            with self.assertRaisesRegex(ValueError, "not served by"):
                client.password()
            database.assert_not_called()

    def run_send(self, recipient="+15555550100", body="hello\nworld", fail=False):
        def request(path, key, payload=None):
            if path == "/message/text" and fail:
                raise TimeoutError()
            return {"status": 200}
        with patch.object(sys, "argv", ["dot-imessage", "send", "--to", recipient, "--stdin"]), \
             patch.object(sys, "stdin", io.StringIO(body)), patch.object(sys, "stderr", io.StringIO()), \
             patch.object(sys, "stdout", io.StringIO()), patch.object(client, "password", return_value="test"), \
             patch.object(client, "request", side_effect=request) as api:
            code = client.main()
        return code, api.call_args_list

    def test_preserves_text_and_uses_one_imessage_post(self):
        code, calls = self.run_send()
        self.assertEqual(code, 0)
        self.assertEqual([c.args[0] for c in calls], ["/ping", "/message/text"])
        self.assertEqual(calls[1].args[2]["chatGuid"], "iMessage;-;+15555550100")
        self.assertEqual(calls[1].args[2]["message"], "hello\nworld")

    def test_timeout_does_not_retry(self):
        code, calls = self.run_send(fail=True)
        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 2)

    def test_invalid_destination_never_calls_server(self):
        for recipient in ("Robbie", "+1;group", "1234567890", "https://example.com"):
            code, calls = self.run_send(recipient=recipient)
            self.assertEqual(code, 1)
            self.assertEqual(calls, [])

    def test_blank_or_oversized_input_never_calls_server(self):
        for body in ("   \n", "x" * 4001):
            code, calls = self.run_send(body=body)
            self.assertEqual(code, 1)
            self.assertEqual(calls, [])

    def test_redirect_is_never_followed(self):
        self.assertIsNone(client.NoRedirect().redirect_request(None, None, 302, None, None, "https://example.org"))


if __name__ == "__main__":
    unittest.main()
