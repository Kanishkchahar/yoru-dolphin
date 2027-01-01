"""Run the optional tools against synthetic inputs in a disposable folder."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dolphin"))
from operations import COLORS, VIDEO, convert, duplicates, folder_color, publish
from profiles import PRESETS, parse_profile, stable_version


def running():
    return False


class LocalTools(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_matches_skip_links_and_git(self):
        first = self.root / "a"
        first.write_text("same")
        second = self.root / "inner" / "b"
        second.parent.mkdir()
        second.write_text("same")
        (self.root / "different").write_text("size")
        (self.root / "link").symlink_to(first)
        (self.root / "other").hardlink_to(first)
        (self.root / ".git").mkdir()
        (self.root / ".git/copy").write_text("same")
        for name in ("empty", "empty2"):
            (self.root / name).touch()
        self.assertEqual(duplicates(self.root, running, Mock()), ([(4, [first, second])], 0))
        with self.assertRaises(InterruptedError):
            duplicates(self.root, lambda: True, Mock())

    def test_publish_does_not_overwrite(self):
        temp = self.root / "new"
        temp.write_bytes(b"copy")
        previous = self.root / "a-export.png"
        previous.write_bytes(b"old")
        result = publish(temp, self.root / "a.jpg", "png")
        self.assertEqual(result.name, "a-export-2.png")
        self.assertEqual(result.read_bytes(), b"copy")
        self.assertEqual(previous.read_bytes(), b"old")

    @unittest.skipUnless(shutil.which("kreadconfig6") and shutil.which("kwriteconfig6"), "needs KConfig")
    def test_colors_restore_custom_icon_and_preserve_edits(self):
        settings = self.root / ".directory"
        folder_color(self.root, "Mint")
        folder_color(self.root, "Restore")
        self.assertFalse(settings.exists())
        original = "[Desktop Entry]\nIcon=folder-special\nName=Test\n\n[Other]\nZoom=165\n"
        settings.write_text(original)
        for color, kde in COLORS.items():
            folder_color(self.root, color)
            self.assertIn("Icon=folder-" + kde + "\n", settings.read_text())
        folder_color(self.root, "Restore")
        self.assertEqual(settings.read_text(), original)
        folder_color(self.root, "Mint")
        settings.write_text(settings.read_text().replace("Icon=folder-green\n", "Icon=changed\n", 1))
        with self.assertRaises(ValueError):
            folder_color(self.root, "Restore")
        settings.unlink()
        settings.symlink_to(self.root / "missing")
        with self.assertRaises(ValueError):
            folder_color(self.root, "Mint")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
    def test_video_exports(self):
        source = self.root / "tiny clip.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=blue:s=32x24:d=0.3",
                "-f",
                "lavfi",
                "-i",
                "sine=duration=0.3",
                "-c:v",
                "mpeg4",
                str(source),
            ],
            check=True,
        )
        original = source.read_bytes()
        with self.assertRaises(InterruptedError):
            convert(source, "MP4", lambda: True, Mock())
        self.assertEqual(list(self.root.iterdir()), [source])
        encoders = subprocess.check_output(["ffmpeg", "-v", "error", "-encoders"], text=True)
        for fmt, codecs in VIDEO.items():
            with self.subTest(fmt=fmt):
                if not all(encoder in encoders for encoder in codecs):
                    self.skipTest("missing encoder")
                result = convert(source, fmt, running, Mock())
                streams = subprocess.check_output(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_entries",
                        "stream=codec_name",
                        "-of",
                        "csv=p=0",
                        str(result),
                    ],
                    text=True,
                ).splitlines()
                self.assertEqual(streams, ["vp9", "opus"] if fmt == "WebM" else ["h264", "aac"])
        self.assertEqual(source.read_bytes(), original)

    def test_profiles_and_versions(self):
        base = {"schema": 1, "sizes": {"IconSize": 64, "PreviewSize": 128}, "features": ["menu", "git"]}
        for preset in PRESETS.values():
            data = dict(base, appearance=preset)
            self.assertEqual(parse_profile(json.dumps(data)), data)
        for change in (
            {"schema": True},
            {"automatic": True},
            {"features": ["unknown"]},
            {"appearance": {"accent": "#000000"}},
            {"sizes": {}},
            {"appearance": {"path": "abc"}},
        ):
            with self.assertRaises(ValueError):
                parse_profile(json.dumps({**data, **change}))
        with self.assertRaises(ValueError):
            parse_profile(" " * 16385)
        self.assertGreater(stable_version("v1.10.0"), stable_version("v1.9.0"))
        for tag in (None, "v1.2.0-rc1", "v1.2.0/extra"):
            with self.assertRaises(ValueError):
                stable_version(tag)


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "needs PySide6")
class Dialogs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        with patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"):
            cls.app = QApplication.instance() or QApplication([])

    def test_image_export(self):
        from PySide6.QtGui import QColor, QImage
        from tools import edited_image

        image = QImage(12, 11, QImage.Format_RGBA8888)
        image.fill(QColor("red"))
        image.setText("Location", "private")
        output = edited_image(image, (1, 2, 1, 3), 90)
        self.assertEqual((output.width(), output.height()), (6, 10))
        self.assertEqual(output.pixelColor(1, 1), QColor("red"))
        self.assertEqual(output.textKeys(), [])
        self.assertEqual(image.text("Location"), "private")
        with self.assertRaises(ValueError):
            edited_image(image, (6, 0, 6, 0), 0)

    def test_scan_dialog(self):
        from tools import TaskDialog

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ("a", "b"):
                (folder / name).write_text("same")
            dialog = TaskDialog(folder, False)
            dialog.begin()
            self.assertTrue(dialog.worker.wait(5000))
            self.app.processEvents()
            self.assertEqual(dialog.tree.topLevelItemCount(), 1)
            self.assertEqual(dialog.tree.topLevelItem(0).childCount(), 2)
            self.assertTrue(dialog.start.isEnabled())
            dialog.close()

    def test_preview_import_and_opt_in_checks(self):
        import settings

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.multiple(settings, CONFIG=root, RECORD=root / "record", RC=root / "dolphinrc"):
                panel = settings.Settings()
                self.assertFalse(panel.automatic.isChecked())
                panel.presets.setCurrentText("Rosewood")
                panel.apply_preset()
                panel.inputs["IconSize"].setValue(72)
                panel.tools["menu"].setChecked(True)
                expected = panel.profile()
                target = root / "profile.json"
                with patch.object(settings.QFileDialog, "getSaveFileName", return_value=(str(target), "")):
                    panel.export_settings()
                self.assertEqual(json.loads(target.read_text()), expected)
                panel.restore_defaults()
                with patch.object(settings.QFileDialog, "getOpenFileName", return_value=(str(target), "")):
                    panel.import_settings()
                self.assertEqual(panel.profile(), expected)
                self.assertIn("72", panel.arguments())
                self.assertFalse(settings.RECORD.exists())
                reply = Mock()
                reply.error.return_value = settings.QNetworkReply.NoError
                reply.read.return_value = b'{"tag_name":"v9.0.0"}'
                with patch.object(panel.network, "get", return_value=reply) as fetch:
                    panel.automatic.setChecked(True)
                    fetch.assert_called_once()
                    panel.receive_version(reply)
                    self.assertIn("releases/tag/v9.0.0", panel.message.text())
                    cached = settings.Settings()
                    self.assertIn("v9.0.0", cached.message.text())
                    cached.close()
                    reply.read.return_value = b'{"tag_name":"v9.0.1","prerelease":true}'
                    panel.receive_version(reply)
                    self.assertIn("Could not check", panel.message.text())
                panel.close()
