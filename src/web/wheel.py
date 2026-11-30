"""Wheel options from the form, their English description, and safe GPX file names."""
import re
from dataclasses import dataclass

OUTPUTS = ("png", "html")
BACKGROUNDS = ("dark", "white", "transparent")
THEMES = ("light", "dark")
CHOOSE_ONE = "Choose one of the options."
MAP_SCALE_ERROR = "Map scale must be between 100 and 400 %."
PAUSE_ERROR = "Pause must be more than 0 minutes."
DISTANCE_ERROR = "Distance cannot be negative."


@dataclass(frozen=True)
class WheelOptions:
    output: str
    background: str
    transparent_theme: str | None
    map_scale: float
    transit_gap_min: float
    transit_min_km: float
    transit_between_files: bool


DEFAULT_OPTIONS = WheelOptions("png", "dark", None, 100.0, 10.0, 1.0, False)


def _field(form, name, default):
    value = form.get(name)
    return default if value in (None, "") else value


def _number(form, name, default):
    try:
        return float(_field(form, name, default))
    except (TypeError, ValueError):
        return None


def parse_options(form):
    errors = {}

    output = _field(form, "output", "png")
    if output not in OUTPUTS:
        errors["output"] = CHOOSE_ONE

    background = _field(form, "background", "dark")
    if background not in BACKGROUNDS:
        errors["background"] = CHOOSE_ONE

    transparent_theme = None
    if background == "transparent":
        transparent_theme = _field(form, "transparent_theme", "light")
        if transparent_theme not in THEMES:
            errors["transparent_theme"] = CHOOSE_ONE

    map_scale = DEFAULT_OPTIONS.map_scale
    if output != "html":
        map_scale = _number(form, "map_scale", map_scale)
        if map_scale is None or not 100 <= map_scale <= 400:
            errors["map_scale"] = MAP_SCALE_ERROR

    transit_gap_min = _number(form, "transit_gap_min", DEFAULT_OPTIONS.transit_gap_min)
    if transit_gap_min is None or not transit_gap_min > 0:
        errors["transit_gap_min"] = PAUSE_ERROR

    transit_min_km = _number(form, "transit_min_km", DEFAULT_OPTIONS.transit_min_km)
    if transit_min_km is None or not transit_min_km >= 0:
        errors["transit_min_km"] = DISTANCE_ERROR

    transit_between_files = form.get("transit_between_files") == "on"

    if errors:
        return None, errors
    return WheelOptions(output, background, transparent_theme, map_scale,
                        transit_gap_min, transit_min_km, transit_between_files), {}


def describe_options(options):
    parts = ["PNG image" if options.output == "png" else "Interactive pages"]
    if options.background == "transparent":
        theme = options.transparent_theme or "light"
        parts.append(f"Transparent, for {theme} backgrounds")
    else:
        parts.append("Dark" if options.background == "dark" else "White")
    if options.output == "png":
        parts.append(f"Map scale {options.map_scale:g} %")
    transit = f"Train or ferry {options.transit_gap_min:g} min, {options.transit_min_km:g} km"
    if options.transit_between_files:
        transit += ", also between rides"
    parts.append(transit)
    return " · ".join(parts)


def is_gpx_name(filename):
    return bool(filename) and filename.lower().endswith(".gpx")


def safe_gpx_name(filename, taken):
    name = re.split(r"[/\\]", filename or "")[-1]
    if name.lower().endswith(".gpx"):
        name = name[:-4]
    name = re.sub(r"[^A-Za-z0-9._\- ]", "_", name)
    name = name.lstrip(". ")
    if not name:
        name = "ride"
    candidate = f"{name}.gpx"
    number = 2
    while candidate in taken:
        candidate = f"{name}-{number}.gpx"
        number += 1
    taken.add(candidate)
    return candidate
