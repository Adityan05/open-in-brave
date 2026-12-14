"""Exercise real installer files and UI with a private, in-memory registry."""

import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

if os.name == "nt":
    from native import installer, setup
    from native.installer import APPS_KEY, CHROME_KEY, HOST

ROOT = Path(__file__).resolve().parents[1]


class MemoryRegistry:
    def __init__(self):
        self.data = {}

    def read(self, key):
        return self.data.get(key)

    def write(self, key, values):
        if values is None:
            self.data.pop(key, None)
        else:
            self.data[key] = values.copy()


@unittest.skipUnless(os.name == "nt", "Windows installer")
class InstallerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "Open & test (1)"
        self.native = self.root / "native"
        self.native.mkdir(parents=True)
        for name in ("Setup.cmd", "Uninstall.cmd", "native/host.py", "native/installer.py",
                     "native/setup.py", "native/start.cmd", "native/open-in-brave.ico"):
            shutil.copyfile(ROOT / name, self.root / name)
        shutil.copytree(ROOT / "extension", self.root / "extension")
        # Only this fixture represents a permanent folder. Legacy TEMP paths still count.
        is_temp = installer.temporary
        temp = patch.object(installer, "temporary", lambda p: p != self.root and is_temp(p))
        temp.start()
        self.addCleanup(temp.stop)
        self.registry = MemoryRegistry()
        self.app = installer.Installer(self.root, self.registry)

    def test_install_repair_remove_and_real_native_launch(self):
        self.assertEqual(self.app.status(), "install")
        self.app.apply()
        self.assertEqual(self.app.status(), "installed")
        meta = self.registry.data[APPS_KEY]
        self.assertEqual(meta["DisplayName"], "Open in Brave")
        self.assertEqual(meta["DisplayVersion"], installer.check_package(self.root))
        self.assertNotIn("powershell", meta["UninstallString"].lower())
        self.assertIn(f'"{self.native / "setup.py"}" --remove', meta["UninstallString"])
        manifest = json.loads(self.app.manifest.read_bytes())
        self.assertEqual(manifest["allowed_origins"], [f"chrome-extension://{installer.EXTENSION_ID}/"])
        self.assertEqual(manifest["name"], HOST)
        # Never pass a real URL to the live subprocess.
        body = b'{"url":"invalid"}'
        proc = subprocess.run([manifest["path"], manifest["allowed_origins"][0], "--parent-window=0"],
                              input=struct.pack("<I", len(body)) + body,
                              capture_output=True, timeout=10, check=True,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        self.assertEqual(struct.unpack("<I", proc.stdout[:4])[0], len(proc.stdout) - 4)
        self.assertFalse(json.loads(proc.stdout[4:])["ok"])
        self.app.launcher.write_text("broken")
        self.assertEqual(self.app.status(), "repair")
        self.app.apply()
        self.assertEqual(self.app.status(), "installed")
        self.app.apply(remove=True)
        self.app.apply(remove=True)
        self.assertEqual(self.registry.data, {})
        self.assertFalse(self.app.manifest.exists())
        self.assertFalse(self.app.launcher.exists())
        self.assertTrue((self.native / "host.py").exists())

    def test_migrate_legacy_registration_and_temporary_folder(self):
        for folder in (self.root, Path(tempfile.gettempdir()) / "Temp1_download.zip" / "Open in Brave"):
            old = folder / "native"
            self.registry.data[CHROME_KEY] = {"": str(old / self.app.manifest.name)}
            self.registry.data[APPS_KEY] = {
                "InstallLocation": str(folder), "DisplayName": "Open in Brave",
                "UninstallString": f'powershell.exe -File "{old / "setup.ps1"}" -Remove',
            }
            self.assertEqual(self.app.status(), "repair")
            self.app.apply()
            self.assertEqual(self.app.status(), "installed")
            self.assertEqual(self.registry.data[CHROME_KEY][""], str(self.app.manifest))

    def test_foreign_registrations_are_protected(self):
        for key, values in (
            (CHROME_KEY, {"": str(ROOT / "native" / self.app.manifest.name)}),
            (CHROME_KEY, {"": str(self.app.manifest), "Extra": "unexpected"}),
            (APPS_KEY, {"InstallLocation": str(self.root), "UninstallString": "foreign"}),
        ):
            self.registry.data = {key: values}
            for remove in (False, True):
                with self.assertRaises(ValueError):
                    self.app.apply(remove)
                self.assertEqual(self.registry.data, {key: values})
                self.assertFalse(self.app.launcher.exists())

    def test_rollback_after_registry_failure(self):
        self.app.launcher.write_bytes(b"previous")
        write = self.registry.write

        def fail_once(key, values):
            write(key, values)
            if key == APPS_KEY and values:
                raise PermissionError("write failed")

        with patch.object(self.registry, "write", fail_once), self.assertRaises(PermissionError):
            self.app.apply()
        self.assertEqual(self.registry.data, {})
        self.assertEqual(self.app.launcher.read_bytes(), b"previous")
        self.assertFalse(self.app.manifest.exists())

    def test_failed_removal_restores_both_entries_and_files(self):
        self.app.apply()
        saved = self.registry.data.copy()
        write = self.registry.write

        def fail_remove(key, values):
            if key == APPS_KEY and values is None:
                raise PermissionError("access denied")
            write(key, values)

        with patch.object(self.registry, "write", fail_remove), self.assertRaises(PermissionError):
            self.app.apply(remove=True)
        self.assertEqual(self.registry.data, saved)
        self.assertEqual(self.app.status(), "installed")

    def test_archive_manager_folders(self):
        for name in ("Temp1_name.zip", "7zOAB12.tmp", "Rar$EXa123"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "ZIP or temporary"):
                installer.check_package(ROOT / name / "project")

    def test_incomplete_or_wrong_extension_stops_before_registration(self):
        (self.root / "extension/manifest.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.app.apply()
        (self.root / "extension/background.js").write_text("")
        with self.assertRaisesRegex(ValueError, "Extract All"):
            self.app.apply()
        self.assertFalse(self.registry.data)
        self.assertFalse(self.app.launcher.exists())

    def test_offscreen_setup_buttons(self):
        root = setup.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        ui = setup.Setup(root, self.app)

        def click():
            ui.primary.invoke()
            self.assertTrue(ui.busy)
            deadline = time.monotonic() + 5
            while ui.busy and time.monotonic() < deadline:
                root.update()
                time.sleep(0.01)
            self.assertFalse(ui.busy)

        with patch.object(self.app, "apply", side_effect=PermissionError("Test failure")):
            click()
            self.assertEqual(ui.primary["text"], "Try again")
        click()
        self.assertEqual(ui.page, "complete")
        self.assertEqual(ui.primary["text"], "Done")
        ui.show(self.app.status())
        ui.secondary.invoke()
        self.assertEqual(ui.page, "repair")
        click()
        self.assertEqual(ui.page, "complete")
        ui.show("remove")
        click()
        self.assertEqual(ui.page, "removed")
        self.assertEqual(self.registry.data, {})
