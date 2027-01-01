"""Local file operations for the optional Yoru Tools dialogs."""

import hashlib
import os
import stat
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

COLORS = {
    "Lavender": "violet",
    "Mint": "green",
    "Sky": "cyan",
    "Rose": "red",
    "Peach": "orange",
    "Gold": "yellow",
}
VIDEO = {
    "MP4": ("libx264", "aac"),
    "WebM": ("libvpx-vp9", "libopus"),
    "MKV": ("libx264", "aac"),
}


def publish(temp, source, suffix):
    """Link a completed export into place without replacing any existing path."""
    for n in range(1, 10001):
        stem = f"{source.stem}-export" + (f"-{n}" if n > 1 else "")
        destination = source.with_name(f"{stem}.{suffix}")
        try:
            os.link(temp, destination)
            return destination
        except FileExistsError:
            continue
    raise FileExistsError("No unused export name found")


def duplicates(folder, cancelled, progress):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Select a local folder.")
    sizes = defaultdict(list)
    hashes = defaultdict(list)
    seen = set()
    skipped = 0

    def inaccessible(error):
        nonlocal skipped
        skipped += 1

    for root, dirs, names in os.walk(folder, onerror=inaccessible, followlinks=False):
        if cancelled():
            raise InterruptedError
        dirs[:] = [name for name in dirs if name != ".git"]
        for name in sorted(names):
            if name == ".git":
                continue
            if cancelled():
                raise InterruptedError
            path = Path(root) / name
            try:
                info = path.lstat()
            except OSError:
                skipped += 1
                continue
            identity = (info.st_dev, info.st_ino)
            if not stat.S_ISREG(info.st_mode) or not info.st_size or identity in seen:
                continue
            seen.add(identity)
            sizes[info.st_size].append((path, identity, info.st_mtime_ns))
            if len(seen) % 500 == 0:
                progress(f"Found {len(seen):,} files…")

    total = sum(len(items) for items in sizes.values() if len(items) > 1)
    count = 0
    for size, items in sizes.items():
        if len(items) == 1:
            continue
        for path, identity, modified in items:
            if cancelled():
                raise InterruptedError
            count += 1
            if count == 1 or count % 50 == 0:
                progress(f"Checking {count:,} of {total:,} candidates…")
            digest = hashlib.sha256()
            try:
                with open(
                    path,
                    "rb",
                    opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW | os.O_NONBLOCK),
                ) as stream:
                    info = os.fstat(stream.fileno())
                    if (info.st_dev, info.st_ino) != identity or not stat.S_ISREG(info.st_mode):
                        skipped += 1
                        continue
                    while chunk := stream.read(1024 * 1024):
                        if cancelled():
                            raise InterruptedError
                        digest.update(chunk)
                    info = os.fstat(stream.fileno())
                    if info.st_mtime_ns != modified or info.st_size != size:
                        skipped += 1
                        continue
            except InterruptedError:
                raise
            except OSError:
                skipped += 1
                continue
            hashes[size, digest.digest()].append(path)
    groups = [(size, sorted(paths)) for (size, _), paths in hashes.items() if len(paths) > 1]
    return sorted(groups, reverse=True), skipped


def folder_color(folder, color):
    """Maintain only the KDE Icon entry and a reversible per-folder override."""
    if folder.is_symlink() or not folder.is_dir() or color not in (*COLORS, "Restore"):
        raise ValueError("Choose a local folder and a listed color.")
    path = folder / ".directory"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("The .directory entry must be a regular file.")
    original = path.read_bytes() if path.exists() else None
    if color == "Restore" and original is None:
        return
    with tempfile.TemporaryDirectory(dir=folder, prefix=".yoru-") as temp:
        staged = Path(temp) / "folder.ini"
        staged.write_bytes(original or b"")
        staged.chmod(stat.S_IMODE(path.stat().st_mode) if original is not None else 0o644)

        def command(group, key):
            return ["--file", str(staged), "--group", group, "--key", key]

        def read(group, key):
            return subprocess.check_output(["kreadconfig6", *command(group, key)], text=True).rstrip("\n")

        def write(group, key, value):
            subprocess.run(
                [
                    "kwriteconfig6",
                    *command(group, key),
                    *(["--", value] if value else ["--delete"]),
                ],
                check=True,
            )

        current = read("Desktop Entry", "Icon")
        managed = read("Yoru", "AppliedIcon")
        if color == "Restore":
            if not managed or current != managed:
                raise ValueError("This folder has no active Yoru color to restore.")
            write("Desktop Entry", "Icon", read("Yoru", "OriginalIcon"))
            write("Yoru", "AppliedIcon", "")
            write("Yoru", "OriginalIcon", "")
        else:
            if not managed or current != managed:
                write("Yoru", "OriginalIcon", current)
            value = "folder-" + COLORS[color]
            write("Yoru", "AppliedIcon", value)
            write("Desktop Entry", "Icon", value)
        if path.is_symlink() or (path.read_bytes() if path.exists() else None) != original:
            raise ValueError("The folder settings changed. Try again.")
        if staged.exists() and staged.read_bytes().strip():
            staged.replace(path)
        elif original is not None:
            path.unlink()


def convert(source, fmt, cancelled, progress):
    video, audio = VIDEO[fmt]
    suffix = fmt.lower()
    with tempfile.TemporaryDirectory(dir=source.parent, prefix=".yoru-") as temp:
        output = Path(temp) / f"copy.{suffix}"
        args = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-n",
            "-protocol_whitelist",
            "file",
            "-i",
            str(source),
            "-map",
            "0:V:0",
            "-map",
            "0:a:0?",
            "-map_metadata",
            "-1",
            "-vf",
            "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            video,
            "-c:a",
            audio,
            "-threads",
            "4",
            str(output),
        ]
        progress(f"Converting to {fmt}…")
        with (
            tempfile.TemporaryFile() as log,
            subprocess.Popen(args, stderr=log, stdout=subprocess.DEVNULL) as proc,
        ):
            while proc.poll() is None:
                if cancelled():
                    proc.kill()
                    proc.wait()
                    raise InterruptedError
                try:
                    proc.wait(timeout=0.25)
                except subprocess.TimeoutExpired:
                    pass
            if proc.returncode:
                log.seek(max(0, log.tell() - 1200))
                raise ValueError(log.read().decode(errors="replace").strip() or "FFmpeg conversion failed.")
        if cancelled():
            raise InterruptedError
        return publish(output, source, suffix)
