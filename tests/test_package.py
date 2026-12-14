"""Check ZIP launch failures without starting setup or modifying the registry."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "nt", "Windows launchers")
class PackageTests(unittest.TestCase):
    def test_both_launchers_start_isolated_python_with_correct_action(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "Open & test (1)"
            native = root / "native"
            native.mkdir(parents=True)
            shutil.copyfile(ROOT / "native/start.cmd", native / "start.cmd")
            (native / "host.py").touch()
            (native / "installer.py").touch()
            result_file = native / "result.txt"
            (native / "setup.py").write_text(
                "import sys, pathlib\n"
                "assert sys.flags.isolated and sys.flags.no_site\n"
                "pathlib.Path(__file__).with_name('result.txt').write_text(str(sys.argv[1:]))\n"
            )
            for name, action in (("Setup.cmd", "[]"), ("Uninstall.cmd", "['--remove']")):
                shutil.copyfile(ROOT / name, root / name)
                result = subprocess.run([os.environ["ComSpec"], "/d", "/c", name], cwd=root,
                                        input=b"\r\n", capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                deadline = time.monotonic() + 5
                while not result_file.exists() and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertEqual(result_file.read_text(), action)
                result_file.unlink()

    def test_launcher_alone_stops_with_extraction_instructions(self):
        for name in ("Setup.cmd", "Uninstall.cmd"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                shutil.copyfile(ROOT / name, Path(folder) / name)
                result = subprocess.run(
                    [os.environ["ComSpec"], "/d", "/c", name], cwd=folder,
                    input=b"\r\n", capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"Extract All", result.stdout)
                self.assertEqual(os.listdir(folder), [name])

    def test_complete_archive_staged_in_temp_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "Open in Brave"
            archive = Path(folder) / "download.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                for pattern in ("*.cmd", "native/start.cmd", "native/*.py", "native/*.ico", "extension/**/*"):
                    for file in ROOT.glob(pattern):
                        if file.is_file():
                            bundle.write(file, file.relative_to(ROOT))
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(project)
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-B", str(project / "native/setup.py"), "--check"],
                capture_output=True, timeout=15,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"temporary folder", result.stderr)
            self.assertFalse((project / "native/launch.cmd").exists())
            self.assertFalse(list((project / "native").glob("*.json")))
