"""Offline tests for the optional release installer."""
import hashlib
import io
import os
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.home = base / "user home"
        self.home.mkdir()
        self.repo = base / "checkout"
        shutil.copytree(ROOT / "release", self.repo / "release")
        shutil.copy(ROOT / "install.sh", self.repo)
        self.env = dict(HOME=str(self.home), PATH=os.environ["PATH"],
                        YORU_DOLPHIN_OFFLINE="1", LOG=str(base / "calls"))

    def invoke(self, program, *args):
        cmd = [self.repo / program, *args]
        if program == "release/install.py":
            cmd = [self.repo / "install.sh", "--release", *args]
        return subprocess.check_output(cmd, env=self.env, cwd=self.home, text=True)

    def test_dependency_preview(self):
        commands = self.repo / "commands"
        commands.mkdir()
        for tool in ("bash", "dirname"):
            (commands / tool).symlink_to(shutil.which(tool))
        self.env["PATH"] = str(commands)
        for manager, package in (("dnf", "kf6-kio-devel"), ("pacman", "qt6-base")):
            (commands / manager).symlink_to(shutil.which("false"))
            preview = self.invoke("install.sh", "--deps", "--dry-run")
            self.assertIn(f"sudo {manager} ", preview)
            self.assertIn(package, preview)
            self.assertNotIn("kitty", preview)

    def cache_dolphin(self):
        # Exercise the actual release launcher with a tiny, locally pinned archive.
        self.archive = self.home / ".cache/yoru-dolphin/yoru-dolphin-1.2.3.tar.gz"
        self.archive.parent.mkdir(parents=True)
        with tarfile.open(self.archive, "w:gz") as archive:
            for script in ("install.py", "settings.py"):
                content = (
                    'import os, sys\nfrom pathlib import Path\n'
                    'with open(os.environ["LOG"], "a") as log:\n'
                    '    print("dolphin" if __file__.endswith("install.py") else "settings", *sys.argv[1:], file=log)\n'
                    'record = Path.home() / ".local/state/yoru-dolphin/installed.json"\n'
                    'if "--remove" in sys.argv:\n    record.unlink(missing_ok=True)\n'
                    'elif __file__.endswith("install.py"):\n'
                    '    record.parent.mkdir(parents=True, exist_ok=True)\n    record.touch()\n'
                ).encode()
                member = tarfile.TarInfo(f"yoru-dolphin-1.2.3/dolphin/{script}")
                member.size = len(content)
                archive.addfile(member, io.BytesIO(content))
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        (self.repo / "release/release.sha256").write_text(f"{digest}  {self.archive.name}\n")

    def test_dolphin_offline(self):
        self.cache_dolphin()
        self.invoke("release/install.py", "--features", "preview,menu")
        self.invoke("release/settings.py")
        self.invoke("release/install.py", "--remove")
        self.assertEqual(Path(self.env["LOG"]).read_text().splitlines(),
                         ["dolphin --features preview,menu", "settings", "dolphin --remove"])

    def test_dolphin_no_download_for_help_preview_or_unused_removal(self):
        self.assertIn("--fetch-only", self.invoke("release/install.py", "--help"))
        self.assertIn("--features menu", self.invoke("release/install.py", "--features", "menu", "--dry-run"))
        self.assertIn("No Yoru Dolphin", self.invoke("release/install.py", "--remove"))
        self.assertEqual(list(self.home.iterdir()), [])

    def test_dolphin_rejects_unsafe_archive_entries(self):
        module = runpy.run_path(str(self.repo / "release/install.py"))
        for name, kind in (("../escape", tarfile.REGTYPE), ("build.sh", tarfile.SYMTYPE)):
            data = io.BytesIO()
            with tarfile.open(fileobj=data, mode="w:gz") as archive:
                entry = tarfile.TarInfo("yoru-dolphin-1.2.3/dolphin/" + name)
                entry.type = kind
                archive.addfile(entry)
            with self.assertRaisesRegex(ValueError, "Unexpected release entry"):
                module["unpack"](data.getvalue(), "1.2.3", self.home)
        self.assertFalse((self.home.parent / "escape").exists())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_dolphin_rejects_corrupt_cache(self):
        self.cache_dolphin()
        self.archive.write_bytes(b"damaged")
        result = subprocess.run([self.repo / "release/install.py"], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No verified offline copy", result.stderr)
        self.assertFalse(Path(self.env["LOG"]).exists())

    def test_dolphin_download_verification(self):
        self.cache_dolphin()
        good = self.archive.read_bytes()
        self.archive.unlink()
        module = runpy.run_path(str(self.repo / "release/install.py"))
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch("urllib.request.urlopen") as fetch:
            os.environ.pop("YORU_DOLPHIN_OFFLINE")
            response = fetch.return_value.__enter__.return_value
            response.geturl.return_value = "https://example.org/archive"
            response.read.return_value = b"damaged"
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                module["main"](["--fetch-only"])
            self.assertFalse(self.archive.exists())
            response.read.return_value = good
            module["main"](["--fetch-only"])
            self.assertEqual(self.archive.read_bytes(), good)
            module["main"](["--fetch-only"])
            self.assertEqual(fetch.call_count, 2)
            self.assertTrue(fetch.call_args.args[0].endswith("/v1.2.3/" + self.archive.name))
