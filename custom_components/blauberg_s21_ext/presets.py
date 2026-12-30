"""Rules for the per-speed supply/extract percentages. No Home Assistant imports.

A set of presets is a dict such as ``{"1_supply": 45, "1_extract": 30, ...}``:
fan level, then side, mapped to a fan percentage.
"""
from __future__ import annotations

SIDES = ("supply", "extract")

# Starting point for fireplace mode on three-speed units: less extraction than
# supply at every speed. Adjustable afterwards.
DEFAULT_FIREPLACE = {
    "1_supply": 45,
    "1_extract": 25,
    "2_supply": 71,
    "2_extract": 45,
    "3_supply": 100,
    "3_extract": 65,
}


def level_name(level: int, max_level: int) -> str:
    """Name a fan level the way the climate entity does."""
    if max_level == 3:
        return {1: "Low", 2: "Medium", 3: "High"}[level]
    return f"Level {level}"


def initial_fireplace(
    normal: dict[str, int], minimum: int, maximum: int
) -> dict[str, int]:
    """First fireplace set for a unit, within the limits it reports."""
    source = DEFAULT_FIREPLACE if normal.keys() == DEFAULT_FIREPLACE.keys() else normal
    return {key: min(max(value, minimum), maximum) for key, value in source.items()}
