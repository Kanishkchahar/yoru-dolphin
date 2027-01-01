"""Portable, validated theme profiles. Never import paths, commands or network preferences."""

import json
import re

from install import FEATURES
from theme import DEFAULTS, appearance

VERSION = "1.1.0"
PRESETS = {
    "Midnight Lavender": DEFAULTS,
    "Sea Glass": {
        **DEFAULTS,
        "background": "#1b2b34",
        "accent": "#93e3d0",
        "radius": 14,
        "gap": 12,
    },
    "Rosewood": {
        **DEFAULTS,
        "background": "#30202c",
        "accent": "#f5aeca",
        "radius": 21,
    },
    "Slate": {
        **DEFAULTS,
        "background": "#1d232e",
        "accent": "#9ec6ff",
        "radius": 8,
        "gap": 7,
        "duration": 0,
    },
}


def parse_profile(data):
    if len(data) > 16384:
        raise ValueError("Settings files must be at most 16 KiB.")
    profile = json.loads(data)
    if not isinstance(profile, dict) or profile.keys() != {
        "schema",
        "appearance",
        "features",
        "sizes",
    }:
        raise ValueError("Choose a Yoru Dolphin settings export.")
    if type(profile["schema"]) is not int or profile["schema"] != 1:
        raise ValueError("Unsupported profile version.")
    profile["appearance"] = appearance(json.dumps(profile["appearance"]))
    sizes = profile["sizes"]
    if (
        not isinstance(sizes, dict)
        or sizes.keys() != {"PreviewSize", "IconSize"}
        or not all(type(n) is int and 16 <= n <= 512 for n in sizes.values())
    ):
        raise ValueError("Invalid zoom sizes.")
    tools = profile["features"]
    if not isinstance(tools, list) or not all(name in FEATURES for name in tools):
        raise ValueError("Unknown optional tool.")
    return profile


def stable_version(tag):
    if not isinstance(tag, str) or not re.fullmatch(r"v[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", tag):
        raise ValueError("Unexpected release tag.")
    return tuple(map(int, tag[1:].split(".")))
