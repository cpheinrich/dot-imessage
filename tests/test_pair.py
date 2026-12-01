import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

BIN = Path(__file__).resolve().parents[1] / "bin"
sys.path.insert(0, str(BIN))
import pair
import remote


class EncryptedPairing(unittest.TestCase):
    def test_mac_to_cloud_round_trip_keeps_plaintext_out_of_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            key = root / "pair-private.pem"
            config = root / "remote.json"
            with patch.object(pair, "KEY", key), patch.object(remote, "CONFIG", config), \
                 patch.object(pair.client, "server_credentials", return_value=("test-secret", 1234)), \
                 patch.object(pair.sys, "platform", "darwin"):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    pair.init()
                public = output.getvalue().splitlines()[1]
                self.assertEqual(key.stat().st_mode & 0o777, 0o600)
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    pair.export(public)
                ciphertext = output.getvalue().splitlines()[1]
                self.assertNotIn("test-secret", output.getvalue())
                with self.assertRaises(ValueError):
                    pair.import_pair("https://example.com", "YmFk")
                self.assertTrue(key.exists())
                self.assertFalse(config.exists())
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    pair.import_pair("https://example.com", ciphertext)
                self.assertNotIn("test-secret", output.getvalue())
                self.assertFalse(key.exists())
                self.assertEqual(config.stat().st_mode & 0o777, 0o600)
                self.assertEqual(json.loads(config.read_text()),
                                 {"url": "https://example.com", "password": "test-secret"})


if __name__ == "__main__":
    unittest.main()
