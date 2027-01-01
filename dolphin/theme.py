"""Validate panel options and render a per-user copy of the KDE palette."""

import configparser
import json
import re

DEFAULTS = {"accent": "#b49beb", "background": "#201e30", "radius": 18, "gap": 9, "duration": 140}
LIMITS = {"radius": (0, 24), "gap": (7, 20), "duration": (0, 400)}


def rgb(color):
    return tuple(bytes.fromhex(color[1:]))


def brightness(color):
    def linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return sum(linear(c / 255) * w for c, w in zip(rgb(color), (0.2126, 0.7152, 0.0722)))


def appearance(text):
    values = json.loads(text)
    if not isinstance(values, dict) or values.keys() - DEFAULTS.keys():
        raise ValueError("Unknown appearance option")
    options = {**DEFAULTS, **values}
    for key, (low, high) in LIMITS.items():
        if type(options[key]) is not int or not low <= options[key] <= high:
            raise ValueError(f"{key} must be between {low} and {high}")
    for key in ("accent", "background"):
        if not isinstance(options[key], str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", options[key]):
            raise ValueError(f"Invalid {key} color")
    if brightness(options["background"]) > 0.038:
        raise ValueError("Choose a darker background to keep filenames readable.")
    if (brightness(options["accent"]) + 0.05) / (brightness(options["background"]) + 0.05) < 4.5:
        raise ValueError("Choose a lighter accent or darker background for readable highlights.")
    return options


def surfaces(options):
    base = rgb(options["background"])

    def shade(factors):
        return "#" + bytes(round(c * factor) for c, factor in zip(base, factors)).hex()

    return shade((0.5, 0.5, 25 / 48)), shade((25 / 32, 0.8, 40 / 48))


def render(source, destination, options):
    if options == DEFAULTS:
        return
    palette = configparser.ConfigParser(interpolation=None)
    palette.optionxform = str
    palette.read(source)

    def csv(color):
        return ",".join(map(str, rgb(color)))

    window, panel = surfaces(options)
    for section in ("Window", "Header", "Header][Inactive"):
        palette["Colors:" + section]["BackgroundNormal"] = csv(window)
    view = palette["Colors:View"]
    view["BackgroundNormal"] = csv(options["background"])
    view["BackgroundAlternate"] = ",".join(
        str(min(255, c + d)) for c, d in zip(rgb(options["background"]), (5, 5, 8))
    )
    if options["accent"] != DEFAULTS["accent"]:
        for section in palette.sections():
            if section.startswith("Colors:"):
                palette[section]["DecorationFocus"] = csv(options["accent"])
                palette[section]["DecorationHover"] = csv(options["accent"])
        view["ForegroundActive"] = csv(options["accent"])
    palette["Yoru"] = {
        "Accent": options["accent"],
        "Window": window,
        "Panel": panel,
        "Radius": str(options["radius"]),
        "Gap": str(options["gap"]),
        "Duration": str(options["duration"]),
    }
    with destination.open("w") as output:
        output.write(source.read_text().split("[ColorEffects:Disabled]")[0])
        palette.write(output, space_around_delimiters=False)
