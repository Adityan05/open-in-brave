"""Per-user Windows registration shared by install, repair and removal."""

import base64
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import winreg


HOST = "com.open_in_brave.host"
EXTENSION_ID = "kdbpfdiehmdnnlglhdjagbffabonekkb"
CHROME_KEY = rf"Software\Google\Chrome\NativeMessagingHosts\{HOST}"
APPS_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{HOST}"
EXTRACT = "Right-click the ZIP, choose Extract All, then open Setup.cmd from a permanent folder such as Documents."


def temporary(path):
    roots = [os.getenv("TEMP"), os.getenv("TMP")]
    roots += [os.path.join(os.environ[k], "Temp") for k in ("LOCALAPPDATA", "SystemRoot") if k in os.environ]
    return any(path.is_relative_to(Path(root).resolve()) for root in roots if root)


def check_package(root):
    if temporary(root) or any(re.fullmatch(r".+\.zip(?:\.\d+)?|7zO[\da-f]+(?:\.tmp)?|Rar\$.+", p, re.I)
                              for p in root.parts):
        raise ValueError(f"Setup cannot install from a ZIP or temporary folder.\n\n{EXTRACT}")
    required = (
        "Setup.cmd", "Uninstall.cmd", "native/start.cmd", "native/installer.py", "native/setup.py",
        "native/host.py", "native/open-in-brave.ico", "extension/manifest.json", "extension/background.js",
        "extension/icons/16.png", "extension/icons/32.png", "extension/icons/48.png", "extension/icons/128.png",
    )
    for name in required:
        file = root / name
        if not file.is_file() or not file.stat().st_size:
            raise ValueError(f"Missing or empty file: {name}.\n\n{EXTRACT}")
    extension = json.loads((root / "extension/manifest.json").read_text(encoding="utf-8-sig"))
    key = base64.b64decode(extension.get("key", ""), validate=True)
    digest = hashlib.sha256(key).hexdigest()[:32]
    if "".join("abcdefghijklmnop"[int(c, 16)] for c in digest) != EXTENSION_ID:
        raise ValueError("This extension does not match the Open in Brave helper.")
    return extension["version"]


class UserRegistry:
    """Only read and write the current user's two application keys."""

    def read(self, name):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, name)
        except FileNotFoundError:
            return None
        with key:
            children, count, _ = winreg.QueryInfoKey(key)
            if children:
                raise ValueError(f"Unexpected subkeys under {name}. No changes made.")
            result = {}
            for i in range(count):
                label, value, kind = winreg.EnumValue(key, i)
                if kind not in (winreg.REG_SZ, winreg.REG_DWORD):
                    raise ValueError(f"Unexpected registry value under {name}.")
                result[label] = value
            return result

    def write(self, name, values):
        if values is None:
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)
            except FileNotFoundError:
                pass
            return
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, name) as key:
            for label, value in values.items():
                kind = winreg.REG_DWORD if isinstance(value, int) else winreg.REG_SZ
                winreg.SetValueEx(key, label, 0, kind, value)


class Installer:
    def __init__(self, root, registry=None):
        self.root = root.resolve()
        self.registry = registry if registry is not None else UserRegistry()
        self.native = self.root / "native"
        self.manifest = self.native / f"{HOST}.json"
        self.launcher = self.native / "launch.cmd"
        self.python = Path(sys.executable).with_name("python.exe")
        self.gui = self.python.with_name("pythonw.exe")
        if not self.gui.is_file():
            self.gui = self.python

    def app_values(self, version):
        return {
            "InstallLocation": str(self.root),
            "DisplayVersion": version,
            "DisplayIcon": f'"{self.native / "open-in-brave.ico"}",0',
            "UninstallString": f'"{self.gui}" -I -S -B "{self.native / "setup.py"}" --remove',
            "NoModify": 1,
            "NoRepair": 1,
            "DisplayName": "Open in Brave",
        }

    def files(self):
        # The URL is carried only in stdin. Escape literal percent signs in the interpreter path.
        command = (
            '@echo off\r\nsetlocal DisableDelayedExpansion\r\n'
            '"%SystemRoot%\\System32\\chcp.com" 65001 >nul\r\n'
            f'"{str(self.python).replace("%", "%%")}" -I -S "%~dp0host.py"\r\n'
        )
        config = {
            "name": HOST, "description": "Open in Brave", "type": "stdio",
            "path": str(self.launcher), "allowed_origins": [f"chrome-extension://{EXTENSION_ID}/"],
        }
        return {self.launcher: command.encode(), self.manifest: json.dumps(config, indent=2).encode()}

    def registrations(self):
        """Accept our folder and recognizable old temp registrations, never another permanent copy."""
        host = self.registry.read(CHROME_KEY)
        app = self.registry.read(APPS_KEY)
        if host is not None:
            path = Path(str(host.get("", "")))
            if (set(host) != {""} or not path.is_absolute() or
                    path.parts[-2:] != ("native", self.manifest.name) or
                    (path != self.manifest and not temporary(path.parent.parent))):
                raise ValueError("Another folder owns the Chrome helper. Use Uninstall.cmd in the original folder first.")
        if app is not None:
            folder = Path(str(app.get("InstallLocation", "")))
            command = str(app.get("UninstallString", ""))
            known = (command.endswith(f'-File "{folder / "native/setup.ps1"}" -Remove') or
                     command.endswith(f'"{folder / "native/setup.py"}" --remove'))
            if (not folder.is_absolute() or app.get("DisplayName") != "Open in Brave" or
                    not known or not app.keys() <= self.app_values("").keys() or
                    (folder != self.root and not temporary(folder))):
                raise ValueError("An existing Installed apps entry belongs to another installation. Check its original folder.")
        return {CHROME_KEY: host, APPS_KEY: app}

    def status(self):
        version = check_package(self.root)
        entries = self.registrations()
        if all(value is None for value in entries.values()):
            return "install"
        if (entries[CHROME_KEY] != {"": str(self.manifest)} or
                entries[APPS_KEY] != self.app_values(version)):
            return "repair"
        for path, expected in self.files().items():
            if not path.is_file() or path.read_bytes() != expected:
                return "repair"
        return "installed"

    def apply(self, remove=False):
        """Called only after confirmation. Restore the previous state if an update fails."""
        if not remove:
            version = check_package(self.root)
            if not self.python.is_file():
                raise ValueError("Could not find python.exe beside the setup interpreter.")
        before = self.registrations()
        after = {
            CHROME_KEY: None if remove else {"": str(self.manifest)},
            APPS_KEY: None if remove else self.app_values(version),
        }
        files = {self.manifest: None, self.launcher: None} if remove else self.files()
        previous = {}
        for path in files:
            if path.is_symlink() or path.resolve().parent != self.native:
                raise ValueError(f"Unexpected link in the helper folder: {path.name}")
            previous[path] = path.read_bytes() if path.exists() else None

        # ExitStack attempts every restoration even if a different resource is locked.
        with ExitStack() as rollback:
            for path, data in files.items():
                if data != previous[path]:
                    rollback.callback(write_generated, path, previous[path])
                    write_generated(path, data)
            for key, values in after.items():
                if values != before[key]:
                    rollback.callback(self.registry.write, key, before[key])
                    self.registry.write(key, values)
                if self.registry.read(key) != values:
                    raise OSError(f"Windows could not verify {key}.")
            rollback.pop_all()


def write_generated(path, data):
    if data is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(data)
