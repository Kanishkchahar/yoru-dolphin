"""Test the portable theme and exercise the installer without touching the desktop."""

import configparser
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "dolphin"


class DolphinTheme(unittest.TestCase):
    @unittest.skipUnless(shutil.which("c++") and shutil.which("pkg-config"), "needs Qt build tools")
    def test_quick_look_navigation(self):
        packages = ["Qt6Widgets", "Qt6Test", "Qt6Network", "Qt6DBus"]
        if subprocess.call(["pkg-config", "--exists", *packages, "KF6CoreAddons"]):
            self.skipTest("needs Qt Test and KDE development packages")
        moc = Path(subprocess.check_output(["pkg-config", "--variable=libexecdir", "Qt6Core"],
                                           text=True).strip()) / "moc"
        kf = Path(subprocess.check_output(["pkg-config", "--variable=includedir", "KF6CoreAddons"],
                                          text=True).strip()).parent
        if not moc.exists() or not (kf / "KIOGui/KIO/PreviewJob").exists():
            self.skipTest("needs moc and KIO development headers")
        flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", *packages], text=True)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = Path(__file__).with_name("dolphin_preview.cpp")
            for unit in (source, ROOT / "preview.cpp"):
                subprocess.run([moc, unit, "-o", base / unit.with_suffix(".moc").name], check=True)
            binary = base / "preview-test"
            includes = ["-I" + str(kf / name) for name in ("KIOGui", "KCoreAddons", "KIO", "KConfigCore")]
            subprocess.run(["c++", "-std=c++20", "-fPIC", "-I", base, "-I", ROOT,
                            "-isystem", kf / "KIOCore", *includes, source, "-o", binary,
                            "-lKF6KIOGui", "-lKF6KIOCore", "-lKF6CoreAddons", *shlex.split(flags)], check=True)
            env = dict(HOME=tmp, PATH=os.environ["PATH"], QT_QPA_PLATFORM="offscreen",
                       XDG_RUNTIME_DIR=tmp, DBUS_SESSION_BUS_ADDRESS=f"unix:path={base}/no-bus")
            result = subprocess.run([binary], env=env, cwd=tmp, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipUnless(all(shutil.which(tool) for tool in ("c++", "pkg-config", "git")),
                         "needs a compiler, pkg-config and Git")
    def test_file_tools(self):
        flags = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Gui"], capture_output=True, text=True)
        if flags.returncode:
            self.skipTest("needs Qt6Gui development packages")
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / "filetools"
            subprocess.run(["c++", "-std=c++20", "-fPIC", "-I", ROOT,
                            Path(__file__).with_name("dolphin_filetools.cpp"), "-o", binary,
                            *shlex.split(flags.stdout)], check=True)
            env = dict(HOME=temp, PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1")
            subprocess.run(["git", "init", "-q"], cwd=temp, env=env, check=True)
            subprocess.run(["git", "remote", "add", "origin", "git@github.com:example/notes.git"],
                           cwd=temp, env=env, check=True)
            subprocess.run([binary], cwd=temp, env=env, check=True)

    @unittest.skipUnless(all(shutil.which(tool) for tool in ("c++", "pkg-config", "git")),
                         "needs a compiler, pkg-config and Git")
    def test_project_and_git_badges(self):
        flags = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Core", "libgit2"],
                               capture_output=True, text=True)
        if flags.returncode:
            self.skipTest("needs Qt6Core and libgit2 development packages")
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            binary = base / "badges"
            subprocess.run(["c++", "-std=c++20", "-fPIC", "-DYORU_PROJECTS", "-DYORU_GIT",
                            "-I", ROOT, Path(__file__).with_name("dolphin_badges.cpp"),
                            "-o", binary, *shlex.split(flags.stdout)], check=True)
            work = base / "repo" / "nested directory"
            work.mkdir(parents=True)
            env = dict(HOME=temp, PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1")

            def git(*args):
                subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                *args], cwd=work.parent, env=env, check=True)

            git("init", "-q")
            (work / ".gitignore").write_text("ignored\n")
            for name in ("clean", "changed[1]", "staged"):
                (work / name).write_text("original")
            git("add", ".")
            git("commit", "-qm", "Baseline")
            git("branch", "upstream-test")
            git("branch", "-q", "--set-upstream-to=upstream-test")
            git("commit", "-qm", "Ahead", "--allow-empty")
            for name in ("changed[1]", "staged", "new file", "ignored", "not requested"):
                (work / name).write_text("edited")
            git("add", "nested directory/staged")
            (work / "plain").mkdir()
            for marker in ("web/package.json", "scripts/pyproject.toml", "infra/main.tf", "containers/Dockerfile"):
                (work / marker).parent.mkdir()
                (work / marker).touch()
            index = work.parent / ".git/index"
            before = index.read_bytes()
            subprocess.run([binary], cwd=work, env=env, check=True)
            self.assertEqual(index.read_bytes(), before)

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

    def test_palette_contrast(self):
        colors = configparser.ConfigParser()
        colors.read(ROOT / "YoruDolphin.colors")

        def luminance(rgb):
            channels = [int(value) / 255 for value in rgb.split(",")]
            linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))

        # The gaps match the toolbar, and rows get brighter up to the selection.
        window = colors["Colors:Window"]["BackgroundNormal"]
        self.assertEqual(window, colors["Colors:Header"]["BackgroundNormal"])
        view = colors["Colors:View"]
        self.assertLess(luminance(window), luminance(view["BackgroundNormal"]))
        self.assertLess(luminance(view["BackgroundNormal"]), luminance(view["BackgroundAlternate"]))
        self.assertLess(luminance(view["BackgroundAlternate"]), luminance(colors["Colors:Selection"]["BackgroundNormal"]))

        # Keep links and status messages readable even when a row is selected.
        for section in colors.sections():
            if not section.startswith("Colors:"):
                continue
            background = luminance(colors[section]["BackgroundNormal"])
            for key, value in colors[section].items():
                if key.startswith("foreground"):
                    with self.subTest(section=section, key=key):
                        self.assertGreaterEqual((luminance(value) + 0.05) / (background + 0.05), 4.5)

    def test_toolbar(self):
        gui = ET.parse(ROOT / "dolphinui.rc")
        actions = [a.get("name") for a in gui.findall("./ToolBar[@name='mainToolBar']/Action")]
        self.assertIn("url_navigators", actions)
        self.assertEqual(actions[-1], "hamburger_menu")
        for name in ("go_back", "go_forward", "icons", "details", "toggle_search", "hamburger_menu"):
            self.assertTrue(gui.find(f"./ActionProperties/Action[@name='{name}']").get("icon"))

    def test_private_icon_resources(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            subprocess.run([sys.executable, ROOT / "icons.py", out], check=True)
            resource = ET.parse(out / "icons.qrc").find("qresource")
            self.assertEqual(resource.get("prefix"), "/icons")
            files = {item.text for item in resource.findall("file")}
            self.assertEqual(len(files), len(resource.findall("file")))
            self.assertIn("Yoru-Dolphin/index.theme", files)
            theme = configparser.ConfigParser()
            theme.read(out / "Yoru-Dolphin/index.theme")
            self.assertIn("Yoru-Line", theme["Icon Theme"]["Inherits"].split(","))
            self.assertIn("64x64/status", theme["Icon Theme"]["Directories"].split(","))
            self.assertIn("Yoru-Dolphin/64x64/status/dialog-information.svg", files)
            for badge in ("source", "branch", "build", "modules", "node", "python", "terraform",
                          "docker", "modified", "untracked", "staged", "conflict"):
                self.assertIn(f"Yoru-Dolphin/64x64/status/yoru-{badge}.svg", files)
            self.assertIn("64x64/mimetypes", theme["Icon Theme"]["Directories"].split(","))
            for video in ("video-mp4", "video-matroska", "video-x-matroska", "video-x-generic"):
                self.assertIn(f"Yoru-Dolphin/64x64/mimetypes/{video}.svg", files)
            documents = (
                "text-plain", "application-pdf",
                "application-vnd.openxmlformats-officedocument.wordprocessingml.document",
                "text-x-python", "application-vnd.android.package-archive", "application-xml",
                "text-x-shellscript", "application-pkcs12", "application-json", "application-zip",
                "image-png", "audio-mpeg", "font-ttf", "text-csv", "text-x-gradle",
            )
            pages = [f"Yoru-Dolphin/64x64/mimetypes/{name}.svg" for name in documents]
            self.assertTrue(set(pages).issubset(files))
            self.assertEqual(len({(out / page).read_bytes() for page in pages}), len(pages))
            mime = out / "Yoru-Dolphin/64x64/mimetypes"
            for name, alias in (("text-x-python", "text-x-python3"),
                                ("application-xml", "text-xml"),
                                ("text-x-shellscript", "application-x-shellscript"),
                                ("application-pkcs12", "application-x-pkcs12")):
                self.assertEqual((mime / f"{name}.svg").read_bytes(), (mime / f"{alias}.svg").read_bytes())
            self.assertNotIn("Yoru-Dolphin/64x64/mimetypes/application-octet-stream.svg", files)
            for size in ("24x24", "64x64"):
                places = out / "Yoru-Dolphin" / size / "places"
                self.assertIn(f"Yoru-Dolphin/{size}/places/folder-blue.svg", files)
                self.assertEqual((places / "folder-blue.svg").read_bytes(), (places / "folder.svg").read_bytes())
            # Verify that the generator produces identical desktop and embedded artwork.
            theme_dir = out / "desktop"
            desktop = theme_dir / "64x64"
            for group in ("places", "mimetypes"):
                (desktop / group).mkdir(parents=True)
            subprocess.run([sys.executable, ROOT / "icons.py", "--desktop", theme_dir], check=True)
            for group in ("places", "mimetypes"):
                for icon in (out / "Yoru-Dolphin/64x64" / group).glob("*.svg"):
                    with self.subTest(icon=icon.name):
                        self.assertEqual((desktop / group / icon.name).read_bytes(), icon.read_bytes())
            for name in files:
                if name.endswith(".svg"):
                    self.assertEqual(ET.parse(out / name).getroot().tag, "{http://www.w3.org/2000/svg}svg")
            for name in ("folder", "inode-directory", "user-home", "folder-documents", "folder-download",
                         "folder-pictures", "folder-music", "folder-videos"):
                for size in ("24x24", "64x64"):
                    self.assertIn(f"Yoru-Dolphin/{size}/places/{name}.svg", files)
            gui = ET.parse(ROOT / "dolphinui.rc")
            for action in gui.findall("./ToolBar[@name='mainToolBar']/Action"):
                prop = gui.find(f"./ActionProperties/Action[@name='{action.get('name')}']")
                if prop is not None and prop.get("icon"):
                    self.assertIn(f"Yoru-Dolphin/24x24/actions/{prop.get('icon')}.svg", files)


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
            '#!/bin/sh\nmkdir -p "$1/styles" "$1/kf6/overlayicon" "$1/kf6/kfileitemaction"\n'
            'echo "$2" > "$1/kf6/kfileitemaction/YoruActions.so"\n'
            'echo test > "$1/styles/YoruPlaces.so"\necho overlay > "$1/kf6/overlayicon/YoruOverlays.so"\n')
        (self.source / "dolphin").write_text("#!/bin/sh\nexit 0\n")
        (self.source / "dolphin").chmod(0o755)
        shutil.copy(self.source / "dolphin", self.source / "filelight")
        self.actions = self.home / ".local/lib/qt6/plugins/kf6/kfileitemaction/YoruActions.so"
        self.rc = self.home / ".config/dolphinrc"
        self.plugin = self.home / ".local/lib/qt6/plugins/styles/YoruPlaces.so"
        self.overlay = self.home / ".local/lib/qt6/plugins/kf6/overlayicon/YoruOverlays.so"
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
        self.assertTrue(self.overlay.is_file())
        self.assertFalse(self.actions.exists())
        icons = self.home / ".local/share/yoru-dolphin/icons.py"
        self.assertEqual(icons.read_bytes(), (ROOT / "icons.py").read_bytes())
        header = icons.with_name("roundedpreview.h")
        self.assertEqual(header.read_bytes(), (ROOT / header.name).read_bytes())
        self.assertFalse((self.home / ".local/share/icons").exists())
        self.assertIn("widgetStyle=YoruPlaces", self.rc.read_text())
        self.assertNotIn("PreviewSize=", self.rc.read_text())
        self.invoke("--remove")
        self.assertFalse(self.plugin.exists())
        self.assertFalse(self.overlay.exists())
        self.assertFalse(icons.exists())
        self.assertFalse(header.exists())
        self.assertFalse(self.rc.exists())

    def test_features(self):
        self.rc.parent.mkdir()
        self.rc.write_text("[PreviewSettings]\nPlugins=imagethumbnail,ffmpegthumbs\n")
        self.invoke("--features", "all")
        self.assertEqual(self.actions.read_text().strip(), "menu,preview,git,projects,sizes")
        self.invoke("--features", "projects,menu")
        self.invoke()
        self.assertEqual(self.actions.read_text().strip(), "menu,projects")
        self.invoke("--features", "none")
        self.assertFalse(self.actions.exists())
        self.assertIn("Plugins=imagethumbnail,ffmpegthumbs", self.rc.read_text())
        self.invoke("--features", "sizes")
        self.assertTrue(self.actions.exists())
        self.invoke("--remove")
        self.assertFalse(self.actions.exists())

    def test_invalid_features(self):
        self.invoke("--features", "menu,typo", success=False)
        self.invoke("--remove", "--features", "none", success=False)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_launcher_ownership(self):
        theme = self.home / ".local/share/icons/Yoru-Line"
        apps = theme / "64x64/apps"
        apps.mkdir(parents=True)
        (theme / "index.theme").touch()
        custom = apps / "dolphin.svg"
        custom.write_text("personal")
        aliases = [apps / f"{name}.svg" for name in
                   ("org.kde.dolphin", "system-file-manager", "dolphin-root")]
        self.invoke()
        self.invoke()
        self.assertEqual(custom.read_text(), "personal")
        for icon in aliases:
            self.assertEqual(icon.read_bytes(), (ROOT / "launcher.svg").read_bytes())
        self.invoke("--remove")
        self.assertEqual(list(apps.iterdir()), [custom])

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

    def test_add_layout_to_existing_theme(self):
        self.rc.parent.mkdir()
        self.rc.write_text("[IconsMode]\nPreviewSize=208\n\n[DetailsMode]\nIconSize=22\n"
                           "\n[PreviewSettings]\nPlugins=imagethumbnail\n")
        self.invoke()
        self.assertIn("PreviewSize=208", self.rc.read_text())
        self.invoke("--layout")
        self.assertIn("PreviewSize=128", self.rc.read_text())
        self.assertIn("IconSize=128", self.rc.read_text())
        self.assertIn("ShowStatusBar=FullWidth", self.rc.read_text())
        self.invoke()
        self.invoke("--remove")
        restored = self.rc.read_text()
        self.assertIn("PreviewSize=208", restored)
        self.assertNotIn("ShowStatusBar=", restored)
        self.assertNotIn("IconSize=128", restored)
        self.assertIn("IconSize=22", restored)
        self.assertIn("Plugins=imagethumbnail", restored)

    def test_layout_keeps_later_zoom_changes(self):
        self.invoke("--layout")
        self.rc.write_text(self.rc.read_text().replace("PreviewSize=128", "PreviewSize=176"))
        self.invoke("--layout")
        self.assertIn("PreviewSize=176", self.rc.read_text())
        self.invoke("--remove")
        self.assertIn("PreviewSize=176", self.rc.read_text())

    def test_custom_appearance_and_zoom(self):
        self.rc.parent.mkdir()
        self.rc.write_text("[IconsMode]\nIconSize=64\nPreviewSize=160\n")
        options = {"background": "#1b2b34", "accent": "#93e3d0", "radius": 0, "gap": 15, "duration": 0}
        self.invoke("--appearance", json.dumps(options), "--icon-size", "96")
        self.assertIn("IconSize=96", self.rc.read_text())
        self.assertIn("PreviewSize=160", self.rc.read_text())
        palette = configparser.ConfigParser()
        palette.read(self.palette)
        self.assertEqual(palette["Colors:View"]["BackgroundNormal"], "27,43,52")
        self.assertEqual(palette["Yoru"]["Accent"], "#93e3d0")
        self.assertEqual(palette.getint("Yoru", "Duration"), 0)
        self.assertEqual(palette.getint("Yoru", "Radius"), 0)
        original = self.palette.read_bytes()
        self.invoke()
        self.assertEqual(self.palette.read_bytes(), original)
        self.invoke("--appearance", "{}", "--icon-size", "128", "--preview-size", "192")
        self.assertEqual(self.palette.read_bytes(), (ROOT / "YoruDolphin.colors").read_bytes())
        self.assertIn("PreviewSize=192", self.rc.read_text())
        self.invoke("--remove")
        self.assertIn("IconSize=64", self.rc.read_text())
        self.assertIn("PreviewSize=160", self.rc.read_text())

    def test_invalid_appearance_does_not_write(self):
        for bad in ({"radius": -1}, {"duration": True}, {"gap": 1}, {"accent": "#111111"},
                    {"background": "#eeeeee"}, {"extra": 1}, {"accent": "#xxxxxx"}):
            self.invoke("--appearance", json.dumps(bad), success=False)
        self.invoke("--preview-size", "513", success=False)
        self.invoke("--remove", "--icon-size", "128", success=False)
        self.assertEqual(list(self.home.iterdir()), [])

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "optional PySide6 settings panel")
    def test_settings_round_trip(self):
        options = {"duration": 0, "radius": 0, "gap": 7, "accent": "#8de4d3"}
        self.invoke("--appearance", json.dumps(options), "--preview-size", "144", "--features", "menu,preview")
        original = self.rc.read_bytes()
        program = """
import json
from settings import QApplication, Settings, DEFAULTS
app = QApplication([])
window = Settings()
window.show()
app.processEvents()
args = window.arguments()
assert '--preview-size' not in args and '--icon-size' not in args
assert window.inputs['PreviewSize'].value() == 144
assert args[args.index('--features') + 1] == 'menu,preview'
options = json.loads(args[args.index('--appearance') + 1])
assert options['radius'] == options['duration'] == 0
assert options['gap'] == 7 and options['accent'] == '#8de4d3'
window.inputs['radius'].setValue(20)
assert window.preview.options['radius'] == 20
window.change('accent', '#010101')
assert not window.apply.isEnabled()
window.reset.click()
assert window.preview.options == DEFAULTS
assert window.apply.isEnabled() and 'none' in window.arguments()
assert window.inputs['PreviewSize'].value() == 128
window.close()
"""
        subprocess.run([sys.executable, "-c", program], cwd=self.source, check=True, timeout=15,
                       env={**self.env, "QT_QPA_PLATFORM": "offscreen"})
        self.assertEqual(original, self.rc.read_bytes())

    def test_keep_symlink(self):
        self.rc.parent.mkdir()
        self.rc.symlink_to(self.home / "elsewhere")
        self.invoke(success=False)
        self.assertFalse(self.plugin.exists())
        self.assertTrue(self.rc.is_symlink())
