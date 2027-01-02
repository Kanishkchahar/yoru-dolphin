#!/usr/bin/env python3
"""Run the pinned standalone Yoru Dolphin release from a verified local archive."""

import hashlib
import http.client
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

RELEASES = "https://github.com/Kanishkchahar/yoru-dolphin/releases/download"
LIMIT = 16 * 1024 * 1024


def pin():
    checksum = Path(__file__).with_name("release.sha256").read_text().strip()
    match = re.fullmatch(r"([0-9a-f]{64}) +yoru-dolphin-([0-9]+\.[0-9]+\.[0-9]+)\.tar\.gz", checksum)
    if not match:
        raise ValueError("Invalid release/release.sha256")
    return match.groups()


def verified_archive(version, digest):
    filename = f"yoru-dolphin-{version}.tar.gz"
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    target = cache / "yoru-dolphin" / filename
    if target.is_symlink():
        raise ValueError(f"Refusing a symlink at {target}")
    if target.exists():
        if not target.is_file():
            raise ValueError(f"Expected a regular file at {target}")
        with target.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        if hashlib.sha256(data).hexdigest() == digest:
            return data
        print(f"Ignoring damaged cached archive {target}", file=sys.stderr)
    if os.environ.get("YORU_DOLPHIN_OFFLINE") == "1":
        raise ValueError(f"No verified offline copy at {target}. Run ./install.sh --release --fetch-only online.")
    url = f"{RELEASES}/v{version}/{filename}"
    print(f"Downloading Yoru Dolphin v{version}", flush=True)
    with urllib.request.urlopen(url, timeout=45) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Release download must use HTTPS")
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 verification failed for {filename}. No release code was run.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staging = Path(temp) / filename
        staging.write_bytes(data)
        staging.replace(target)
    return data


def unpack(data, version, destination):
    # Extract only regular files directly in dolphin/. Ignore the rest of the
    # repository and reject links and nested paths in the source directory.
    prefix = f"yoru-dolphin-{version}/dolphin/"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            if not member.name.startswith(prefix):
                continue
            name = member.name[len(prefix):]
            if not member.isfile() or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name):
                raise ValueError(f"Unexpected release entry {member.name}")
            target = destination / name
            with archive.extractfile(member) as source, target.open("xb") as output:
                output.write(source.read())
            if name == "build.sh":
                target.chmod(0o755)


def main(args):
    digest, version = pin()
    if args in (["-h"], ["--help"]):
        print(f"Yoru Dolphin v{version} release launcher")
        print("  --fetch-only  Verify and cache the release without installing")
        print("  --settings    Open the Yoru Settings panel")
        print("  --dry-run     Show the plan without downloading or writing")
        print("  --remove      Restore the previous Dolphin settings")
        print("  --layout      Apply the 128px icon layout and full-width status bar")
        print("  --features    Choose all, none or a list from menu,preview,git,projects,sizes")
        print("Other options are forwarded to the standalone installer.")
        return 0
    if "--dry-run" in args:
        action = "build and install YoruPlaces"
        if "--remove" in args:
            action = "restore the previous theme"
        elif "--fetch-only" in args:
            action = "cache the archive"
        elif "--settings" in args:
            action = "open Yoru Settings"
        print(f"Would verify Yoru Dolphin v{version}, then {action}. No download or changes.")
        options = [arg for arg in args if arg not in ("--remove", "--dry-run", "--fetch-only", "--settings")]
        if options:
            print("Installer options:", *options)
        return 0
    if args == ["--remove"]:
        state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
        if not (state / "yoru-dolphin/installed.json").exists():
            print("No Yoru Dolphin installation recorded.")
            return 0
    data = verified_archive(version, digest)
    if args == ["--fetch-only"]:
        print(f"Verified Yoru Dolphin v{version} (SHA-256).")
        return 0
    with tempfile.TemporaryDirectory(prefix="yoru-dolphin-") as temp:
        directory = Path(temp)
        unpack(data, version, directory)
        if args == ["--settings"]:
            return subprocess.call([sys.executable, "-B", directory / "settings.py"])
        return subprocess.call([sys.executable, "-B", directory / "install.py", *args])


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, tarfile.TarError, http.client.HTTPException, EOFError) as error:
        sys.exit(f"Yoru Dolphin: {error}")
