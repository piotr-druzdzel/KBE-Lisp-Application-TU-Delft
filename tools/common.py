"""Paths, the aircraft and the palette shared by the tools."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"  # what the container handed over
RESULTS = ROOT / "results"
IMAGES = ROOT / "docs" / "images"


@dataclass(frozen=True)
class Aircraft:
    folder: str
    name: str
    description: str

    @property
    def results(self) -> Path:
        return RESULTS / self.folder

    def read(self, name: str) -> Any:
        return json.loads((self.results / name).read_text())


AIRCRAFT = (
    Aircraft("boeing_747", "Boeing 747", "low wing, conventional tail, four engines under the wing"),
    Aircraft("douglas_dc_10_30", "Douglas DC-10-30", "low wing, conventional tail, the third engine at the fin"),
    Aircraft("antonov_148", "Antonov An-148", "high wing with anhedral, T-tail, two engines under the wing"),
    Aircraft("embraer_145", "Embraer 145", "low wing, T-tail, two engines on the aft fuselage"),
    Aircraft("cessna_citation", "Cessna Citation", "cruciform tail, two engines on the aft fuselage"),
    Aircraft("cirrus_sf50", "Cirrus SF50", "V-tail, three engines on the aft fuselage"),
)

TAIL_TYPES = ("Conventional", "T-tail", "Cruciform", "V-tail", "C-tail", "H-tail")

BLUE, ORANGE, GREEN, VIOLET, GREY = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#9c9c9c"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

# The parts of an aircraft keep their colours in the models and in the charts.
PARTS = {"wing": BLUE, "tail": GREEN, "fin": ORANGE, "engine": VIOLET, "fuselage": "#dfe3e8", "nose": "#c9ced6"}


def part(name: str) -> str:
    """The part a surface belongs to, from its place in the object tree."""
    if name.startswith("wing-assembly"):
        return "wing"
    if name.startswith("engine-assembly"):
        return "engine"
    if name.startswith("tail-assembly"):
        return "fin" if name.endswith("fin-loft") else "tail"
    return "fuselage" if name.startswith("mid-fuselage") else "nose"
