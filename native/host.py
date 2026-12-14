"""Handle one Chrome sendNativeMessage request, then exit."""

import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from urllib.parse import urlsplit


MAX_MESSAGE = 256 * 1024
LENGTH = struct.Struct("<I")  # Windows native messaging uses little-endian uint32.


def read_request(stream):
    header = stream.read(LENGTH.size)
    if len(header) != LENGTH.size:
        raise ValueError
    size, = LENGTH.unpack(header)
    if not 0 < size <= MAX_MESSAGE:
        raise ValueError
    payload = stream.read(size)
    if len(payload) != size:
        raise ValueError
    message = json.loads(payload.decode("utf-8"))
    if not isinstance(message, dict) or message.keys() != {"url"}:
        raise ValueError
    return message["url"]


def validate_url(url):
    if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
        raise ValueError
    if any(c.isspace() or ord(c) < 32 or c in '\x7f"' for c in url):
        raise ValueError
    parts = urlsplit(url)
    if not parts.hostname or "\\" in parts.netloc:
        raise ValueError
    # Accessing port checks its syntax and range. Reject unpaired surrogates too.
    _ = parts.port
    url.encode("utf-8")


def find_brave():
    for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.environ.get(name)
        if root and Path(root).is_absolute():
            path = Path(root) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe"
            if path.is_file():
                return path
    return None


def handle_request(stream):
    try:
        url = read_request(stream)
        validate_url(url)
    except (ValueError, RecursionError):
        return {"ok": False, "error": "Invalid request. An HTTP or HTTPS URL is required."}

    brave = find_brave()
    if not brave:
        return {"ok": False, "error": "Brave was not found. Check the Brave installation."}

    # Keep the URL out of cmd.exe and prevent Brave from inheriting Chrome's pipes.
    try:
        subprocess.Popen(
            [str(brave), url],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return {"ok": False, "error": "Could not launch Brave. Check the installation and URL length."}
    return {"ok": True}


def main():
    if sys.platform == "win32":
        import msvcrt

        for stream in (sys.stdin, sys.stdout):
            msvcrt.setmode(stream.fileno(), os.O_BINARY)

    response = json.dumps(handle_request(sys.stdin.buffer)).encode("utf-8")
    sys.stdout.buffer.write(LENGTH.pack(len(response)) + response)
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
