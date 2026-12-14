import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from native import host


def frame(message):
    data = json.dumps(message, ensure_ascii=False).encode("utf-8")
    return struct.pack("<I", len(data)) + data


class HostTests(unittest.TestCase):
    @patch.object(host, "find_brave", return_value=Path("Program Files/Brave/brave.exe"))
    @patch.object(host.subprocess, "Popen")
    def test_original_url_is_one_argument(self, launch, find):
        for url in (
            "https://youtu.be/abc?t=1m23s&list=A%2fb&x=&x=+3#t=83",
            "http://[::1]:8080/путь?q=100%25&text=%PATH%#t=04:19",
            "HTTPS://Example.COM:443/a/../b?x=1&x=2&b=(hello)!#",
        ):
            with self.subTest(url=url):
                result = host.handle_request(io.BytesIO(frame({"url": url})))
                self.assertEqual(result, {"ok": True})
                launch.assert_called_once_with(
                    [str(find.return_value), url], stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                launch.reset_mock()

    @patch.object(host.subprocess, "Popen")
    def test_rejects_non_web_and_malformed_requests(self, launch):
        urls = [
            None, True, [], 123, "", "file:///C:/test", "javascript:alert(1)",
            "data:text/plain,hi", "mailto:a@example.org", "chrome://settings",
            "ftp://example.org/", "--incognito", "https:///path", "https://:80",
            " http://example.org", "https://ex ample.org", "http://[invalid",
            "https://example.org:65536", "http://example.org\\@other",
            'https://example.org/"', "https://example.org/\x00", "https://a/\n",
        ]
        messages = [{"url": url} for url in urls]
        messages.extend([{}, [], {"url": "http://example.org", "args": ["--flag"]}])
        for message in messages:
            with self.subTest(message=message):
                self.assertFalse(host.handle_request(io.BytesIO(frame(message)))["ok"])
        launch.assert_not_called()

    @patch.object(host.subprocess, "Popen")
    def test_invalid_frames(self, launch):
        for data in (
            b"", b"\x03", bytes(4), struct.pack("<I", host.MAX_MESSAGE + 1),
            b"\x02\x00\x00\x00{", b"\x01\x00\x00\x00{", b"\x01\x00\x00\x00\xff",
        ):
            self.assertFalse(host.handle_request(io.BytesIO(data))["ok"])
        launch.assert_not_called()

    def test_install_locations(self):
        with tempfile.TemporaryDirectory() as root:
            exe = Path(root) / "BraveSoftware/Brave-Browser/Application/brave.exe"
            exe.parent.mkdir(parents=True)
            exe.touch()
            for key in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                with patch.dict(os.environ, {key: root}, clear=True):
                    self.assertEqual(host.find_brave(), exe)

    @patch.object(host, "find_brave", return_value=Path("brave.exe"))
    @patch.object(host.subprocess, "Popen", side_effect=OSError)
    def test_launch_error_does_not_expose_url(self, launch, find):
        result = host.handle_request(io.BytesIO(frame({"url": "https://example.org/?secret"})))
        self.assertFalse(result["ok"])
        self.assertNotIn("secret", result["error"])

    @patch.dict(os.environ, {}, clear=True)
    @patch.object(host.subprocess, "Popen")
    def test_missing_brave(self, launch):
        result = host.handle_request(io.BytesIO(frame({"url": "https://example.org/"})))
        self.assertIn("Brave was not found", result["error"])
        launch.assert_not_called()

    def test_real_process_binary_protocol(self):
        # Use a non-URL so this subprocess never needs a browser.
        result = subprocess.run(
            [sys.executable, "-I", "-S", host.__file__],
            input=frame({"url": "invalid"}),
            capture_output=True, check=True, timeout=10,
        )
        self.assertEqual(result.stderr, b"")
        self.assertEqual(struct.unpack("<I", result.stdout[:4])[0], len(result.stdout) - 4)
        self.assertIn("Invalid request", json.loads(result.stdout[4:])["error"])


if __name__ == "__main__":
    unittest.main()
