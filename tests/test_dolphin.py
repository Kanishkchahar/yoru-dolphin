"""Test the portable theme and exercise the installer without touching the desktop."""

import configparser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "dolphin"


class DolphinTheme(unittest.TestCase):
    def test_theme(self):
        colors = configparser.ConfigParser()
        colors.read(ROOT / "YoruDolphin.colors")
        self.assertEqual(colors["General"]["ColorScheme"], "YoruDolphin")
        self.assertEqual(json.loads((ROOT / "yoru.json").read_text())["Keys"], ["YoruPlaces"])
        for section in ("View", "Header", "Window", "Selection", "Button"):
            for key in ("BackgroundNormal", "BackgroundAlternate", "ForegroundNormal"):
                rgb = colors["Colors:" + section][key].split(",")
                self.assertEqual(len(rgb), 3)
                self.assertTrue(all(0 <= int(c) <= 255 for c in rgb))

    def test_toolbar(self):
        gui = ET.parse(ROOT / "dolphinui.rc")
        actions = [a.get("name") for a in gui.findall("./ToolBar[@name='mainToolBar']/Action")]
        self.assertIn("url_navigators", actions)
        self.assertEqual(actions[-1], "hamburger_menu")
        for name in ("go_back", "go_forward", "icons", "details", "toggle_search", "hamburger_menu"):
            self.assertTrue(gui.find(f"./ActionProperties/Action[@name='{name}']").get("icon"))


@unittest.skipUnless(shutil.which("kwriteconfig6") and shutil.which("kreadconfig6") and os.geteuid(),
                     "needs non-root KDE configuration tools")
class DolphinInstall(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.home = base / "new user"
        self.home.mkdir()
        self.source = base / "theme"
        shutil.copytree(ROOT, self.source)
        # Exercise real KDE preference reads/writes even on hosts without Qt headers.
        (self.source / "build.sh").write_text(
            '#!/bin/sh\nmkdir -p "$1/styles"\necho test > "$1/styles/YoruPlaces.so"\n')
        (self.source / "dolphin").write_text("#!/bin/sh\nexit 0\n")
        (self.source / "dolphin").chmod(0o755)
        self.rc = self.home / ".config/dolphinrc"
        self.plugin = self.home / ".local/lib/qt6/plugins/styles/YoruPlaces.so"
        self.palette = self.home / ".local/share/color-schemes/YoruDolphin.colors"
        self.env = dict(HOME=str(self.home), PATH=f"{self.source}:{os.environ['PATH']}",
                        DBUS_SESSION_BUS_ADDRESS=f"unix:path={base}/no-bus")

    def invoke(self, *args, success=True):
        p = subprocess.run([sys.executable, self.source / "install.py", *args],
                           env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(p.returncode == 0, success, p.stdout + p.stderr)

    def test_fresh(self):
        self.invoke("--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])
        self.invoke()
        self.assertTrue(self.plugin.is_file())
        self.assertIn("widgetStyle=YoruPlaces", self.rc.read_text())
        self.invoke("--remove")
        self.assertFalse(self.plugin.exists())
        self.assertFalse(self.rc.exists())

    def test_upgrade_and_restore(self):
        self.rc.parent.mkdir()
        self.rc.write_text("[KDE]\nwidgetStyle=Breeze\n\n[IconsMode]\nPreviewSize=147\n")
        self.palette.parent.mkdir(parents=True)
        self.palette.write_text("original")
        self.invoke()
        self.invoke()
        self.rc.write_text(self.rc.read_text().replace("YoruDolphin", "Custom"))
        self.plugin.write_text("locally modified")
        self.invoke(success=False)
        self.invoke("--remove")
        self.assertEqual(self.plugin.read_text(), "locally modified")
        self.assertEqual(self.palette.read_text(), "original")
        self.assertIn("widgetStyle=Breeze", self.rc.read_text())
        self.assertIn("ColorScheme=Custom", self.rc.read_text())
        self.assertIn("PreviewSize=147", self.rc.read_text())

    def test_keep_symlink(self):
        self.rc.parent.mkdir()
        self.rc.symlink_to(self.home / "elsewhere")
        self.invoke(success=False)
        self.assertFalse(self.plugin.exists())
        self.assertTrue(self.rc.is_symlink())
