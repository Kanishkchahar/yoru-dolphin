#!/usr/bin/env python3
"""Install or undo the per-user Yoru Dolphin style without copying session state."""

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from theme import appearance, render


def parse_appearance(text):
    try:
        return appearance(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


SOURCE = Path(__file__).resolve().parent
HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
STATE = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "yoru-dolphin"
PLUGIN = HOME / ".local/lib/qt6/plugins"
RC = CONFIG / "dolphinrc"
RECORD = STATE / "installed.json"
ENV_FILE = CONFIG / "environment.d/90-yoru-dolphin.conf"
ACTION_PLUGIN = PLUGIN / "kf6/kfileitemaction/YoruActions.so"
FEATURES = ("menu", "preview", "git", "projects", "sizes")


def features(value):
    if value == "all":
        return list(FEATURES)
    if value == "none":
        return []
    requested = value.split(",")
    if not set(requested).issubset(FEATURES):
        raise argparse.ArgumentTypeError("Choose all, none or a comma-separated subset of " + ", ".join(FEATURES))
    return [feature for feature in FEATURES if feature in requested]


SETTINGS = [
    ("UiSettings", "ColorScheme", "YoruDolphin"),
    ("KDE", "widgetStyle", "YoruPlaces"),
    ("KFileDialog Settings", "Places Icons Auto-resize", "false"),
    ("KFileDialog Settings", "Places Icons Static Size", "22"),
]
LAYOUT = [
    ("IconsMode", "PreviewSize", "128"),
    ("IconsMode", "IconSize", "128"),
    ("General", "ShowStatusBar", "FullWidth"),
]
FILES = {
    PLUGIN / "styles/YoruPlaces.so": "styles/YoruPlaces.so",
    PLUGIN / "kf6/overlayicon/YoruOverlays.so": "kf6/overlayicon/YoruOverlays.so",
    ACTION_PLUGIN: "kf6/kfileitemaction/YoruActions.so",
    DATA / "color-schemes/YoruDolphin.colors": "YoruDolphin.colors",
    DATA / "kxmlgui5/dolphin/dolphinui.rc": "dolphinui.rc",
    **{DATA / "yoru-dolphin" / name: name for name in
       ("build.sh", "icons.py", "places.cpp", "overlays.cpp", "overlays.json", "yoru.json", "README.md",
        "actions.cpp", "actions.json", "filetools.h", "preview.cpp", "roundedpreview.h", "badges.h",
        "navigation.h", "projects.h", "tools.py", "operations.py")},
}


def digest(contents):
    return hashlib.sha256(contents).hexdigest() if contents is not None else None


def read(path):
    if path.is_symlink():
        raise SystemExit(f"Keeping symlink {path}. No changes made.")
    return path.read_bytes() if path.exists() else None


def replace(path, contents, mode):
    """Replace a loaded plugin by rename, never by truncating its mapped inode."""
    if contents is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(stream.name)
    try:
        with stream:
            stream.write(contents)
        tmp.chmod(mode)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def configure(work, original, record, remove, layout, sizes):
    # Stage only Dolphin's preferences. Let KDE preserve its own escaping rules.
    staged = work / "dolphinrc"
    staged.write_bytes(original or b"")
    keys = record["keys"]
    # The layout can be added to an existing installation. Capture each
    # preference once, when we first manage it, and keep later user edits.
    tracked = {(group, key) for group, key, _, _ in keys}
    if not remove:
        requested = {(g, k): value for g, k, value in SETTINGS + (LAYOUT if layout else [])}
        requested.update(sizes)
        for (group, key), value in requested.items():
            if (group, key) not in tracked:
                args = ["--file", str(staged), "--group", group, "--key", key]
                old = subprocess.check_output(["kreadconfig6", *args, "--default", "__unset__"],
                                              text=True).rstrip("\n")
                keys.append([group, key, value, None if old == "__unset__" else old])
    for entry in keys:
        group, key, value, old = entry
        args = ["--file", str(staged), "--group", group, "--key", key]
        if (group, key) in sizes:
            # An explicit zoom edit keeps the first backup for removal.
            value = entry[2] = sizes[group, key]
        elif (group, key) in tracked:
            now = subprocess.check_output(["kreadconfig6", *args], text=True).rstrip("\n")
            if now != value:
                print(f"Keeping changed setting {key}")
                continue
            if remove:
                value = old
        subprocess.run(["kwriteconfig6", *args, "--delete" if value is None else value], check=True)
    result = staged.read_bytes()
    if remove and not record["had_rc"] and not result.strip():
        return None
    return result


def apply(work, remove, layout, record, sizes):
    destinations = FILES.copy()
    # Older icon packs own their launcher files. Only supply missing aliases.
    theme = DATA / "icons/Yoru-Line"
    for alias in ("org.kde.dolphin", "dolphin", "dolphin-root", "system-file-manager"):
        icon = theme / "64x64/apps" / (alias + ".svg")
        if str(icon) in record["files"] or (not remove and (theme / "index.theme").is_file()
                                           and not icon.exists() and not icon.is_symlink()):
            destinations[icon] = "launcher.svg"
    if str(ENV_FILE) in record["files"] or (not remove and
            str(PLUGIN) not in os.environ.get("QT_PLUGIN_PATH", "").split(os.pathsep)):
        destinations[ENV_FILE] = ENV_FILE.name
        (work / ENV_FILE.name).write_text(
            'QT_PLUGIN_PATH="${HOME}/.local/lib/qt6/plugins${QT_PLUGIN_PATH:+:${QT_PLUGIN_PATH}}"\n')
    if set(record["files"]) - set(map(str, destinations)):
        raise SystemExit("XDG paths changed. Run again with the original home and XDG paths.")
    changes = {}
    for path, name in destinations.items():
        disabled = path == ACTION_PLUGIN and not {"menu", "sizes"}.intersection(record.get("features", []))
        entry = record["files"].get(str(path))
        if (remove or disabled) and not entry:
            continue
        before = read(path)
        mode = path.stat().st_mode & 0o777 if before is not None else 0o644
        if entry and digest(before) != entry["installed"]:
            if remove:
                print(f"Keeping modified file {path}")
                continue
            raise SystemExit(f"Local edits found in {path}. Back up or merge them before reinstalling.")
        if remove or disabled:
            after = (STATE / entry["backup"]).read_bytes() if entry["backup"] else None
            new_mode = entry["mode"]
            del record["files"][str(path)]
        else:
            after = (work / name if (work / name).exists() else SOURCE / name).read_bytes()
            new_mode = 0o755 if name.endswith((".so", ".sh")) else 0o644
            if not entry:
                backup = None
                if before is not None:
                    backup = f"original-{digest(before)}"
                    replace(STATE / backup, before, 0o600)
                entry = record["files"][str(path)] = {"backup": backup, "mode": mode}
            entry["installed"] = digest(after)
        if before != after:
            changes[path] = (before, mode, after, new_mode)

    before = read(RC)
    after = configure(work, before, record, remove, layout, sizes)
    if before != after:
        mode = RC.stat().st_mode & 0o777 if before is not None else 0o600
        changes[RC] = (before, mode, after, mode)
    applied = []
    try:
        for path, (old, mode, data, new_mode) in changes.items():
            if read(path) != old:
                raise RuntimeError(f"{path} changed during installation")
            replace(path, data, new_mode)
            applied.append((path, old, mode))
        replace(RECORD, None if remove else json.dumps(record, indent=2).encode(), 0o600)
    except BaseException:
        for path, old, mode in reversed(applied):
            replace(path, old, mode)
        raise
    print("Previous Dolphin settings restored." if remove else "Yoru Dolphin installed.")
    if ENV_FILE in changes:
        print("Sign out and back in to refresh the Qt plugin search path.")
    else:
        print("Reopen Dolphin to refresh the style.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--remove", action="store_true", help="restore the previous Dolphin settings")
    mode.add_argument("--layout", action="store_true", help="use 128px icons and previews and a full-width status bar")
    parser.add_argument("--features", type=features, help="all, none or a comma-separated list of " + ", ".join(FEATURES))
    parser.add_argument("--dry-run", action="store_true", help="preview without building or writing")
    parser.add_argument("--appearance", type=parse_appearance, help="JSON theme options from Yoru Settings")
    parser.add_argument("--icon-size", type=int, help="Icons view size in pixels (16–512)")
    parser.add_argument("--preview-size", type=int, help="Icons view preview size in pixels (16–512)")
    args = parser.parse_args()
    sizes = {}
    for key, value in (("IconSize", args.icon_size), ("PreviewSize", args.preview_size)):
        if value is not None:
            if not 16 <= value <= 512:
                parser.error("Sizes must be between 16 and 512 pixels")
            sizes["IconsMode", key] = str(value)
    if args.remove and (args.appearance or sizes):
        parser.error("Appearance and zoom cannot be set during removal")
    if args.remove and args.features is not None:
        parser.error("--features cannot be used with --remove")
    if args.dry_run:
        print("Would restore Yoru Dolphin backups." if args.remove else
              "Would build YoruPlaces and install the Dolphin palette, toolbar and panel settings.")
        if args.appearance:
            print("Appearance:", json.dumps(args.appearance))
        for (_, key), value in sizes.items():
            print(f"Would set {key} to {value}px")
        if args.layout:
            print("Would also set 128px Icons view sizes and show the full-width status bar.")
        if args.features is not None:
            print("Optional features:", ", ".join(args.features) or "none")
        print(f"Backup directory: {STATE}")
        return
    if os.geteuid() == 0:
        raise SystemExit("Run as your desktop user without sudo.")
    if args.remove and not RECORD.exists():
        print("No Yoru Dolphin installation recorded.")
        return
    for tool in ["kwriteconfig6", "kreadconfig6"] + ([] if args.remove else ["dolphin", "pkg-config"]):
        if not shutil.which(tool):
            raise SystemExit(f"Missing {tool}. See dolphin/README.md.")
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / "lock").open("a") as lock, tempfile.TemporaryDirectory() as temp:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.remove and not RECORD.exists():
            return
        record = json.loads(RECORD.read_text()) if RECORD.exists() else {"files": {}, "keys": [], "had_rc": RC.exists()}
        if not args.remove:
            if args.appearance is not None:
                record["appearance"] = args.appearance
            if "appearance" in record:
                render(SOURCE / "YoruDolphin.colors", Path(temp) / "YoruDolphin.colors", record["appearance"])
            selected = args.features if args.features is not None else record.get("features", [])
            record["features"] = selected
            if "sizes" in selected and not shutil.which("filelight"):
                raise SystemExit("Install Filelight to enable folder size charts.")
            print("Optional features:", ", ".join(selected) or "none")
            subprocess.run([SOURCE / "build.sh", temp, ",".join(selected)], check=True)
        apply(Path(temp), args.remove, args.layout, record, sizes)


if __name__ == "__main__":
    main()
