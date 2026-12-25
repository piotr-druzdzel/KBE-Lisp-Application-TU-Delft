"""Turns what the container handed over (build/) into results/.

For every aircraft: the sizes, sections and surfaces, the drawings and reports, the Q3D input, an IGES
and an STL model. For all of them together: the six tail types, and the three checks, the drawn geometry
against the sizes it was drawn for, the handbook formulas against a vortex lattice, and XFOIL against
measurements in a wind tunnel.

    uv run python collect.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pymupdf

import cad
import vortex_lattice
from common import AIRCRAFT, BUILD, RESULTS, TAIL_TYPES
from geometry import FINS, compare, position_in_wake, read_surfaces, rudder_in_clean_air, surfaces

STAGGERS = (0, 10)
SHOWN = "boeing_747"  # its six tails are drawn in the README

# The maximum lift coefficient of airfoils with a smooth surface at a Reynolds number of 9 million, and its angle of
# attack: read off the charts on pages 131 to 138 of NACA Report 824 (Abbott, von Doenhoff, Stivers: Summary of Airfoil
# Data, 1945).
WIND_TUNNEL = {
    "NACA 0006": (0.92, 9),
    "NACA 0009": (1.32, 13),
    "NACA 1408": (1.35, 14),
    "NACA 1410": (1.51, 14),
    "NACA 1412": (1.58, 15),
    "NACA 2412": (1.67, 16),
    "NACA 2415": (1.63, 16),
    "NACA 2418": (1.47, 14),
}


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=1) + "\n")


def compress(source: Path, target: Path) -> None:
    """The same drawing with its streams compressed; GDL writes them as plain text."""
    with pymupdf.open(source) as document:
        document.set_metadata({})
        document.save(target, garbage=4, deflate=True, no_new_id=True)


def tail_cases(folder: str) -> list[tuple[int, int, dict[str, Any]]]:
    return [
        (
            tail,
            stagger,
            json.loads((BUILD / f"{folder}-tails" / f"tail-type-{tail}-stagger-{stagger}.json").read_text()),
        )
        for stagger in STAGGERS
        for tail in range(len(TAIL_TYPES))
    ]


def tail_study(folder: str) -> list[dict[str, Any]]:
    """The sizes of one aircraft with each tail type, the fin in place."""
    rows = []
    for tail, stagger, case in tail_cases(folder):
        g, a = case["sizing"]["geometry"], case["sizing"]["analysis"]
        if stagger == 0:
            parts = surfaces(case["surfaces"])
            rudder = rudder_in_clean_air(parts, case["sizing"])
            rows.append(
                {
                    "tail": TAIL_TYPES[tail],
                    "horizontal_area": round(g["tail_area"], 3),
                    "horizontal_arm": round(g["l-h"], 3),
                    "vertical_area": round(FINS[tail] * g["s-v"], 3),
                    "vertical_arm": round(g["l-v"], 3),
                    "horizontal_weight_kg": round(a["ht_weight_kg"], 2),
                    "vertical_weight_kg": round(a["vt_weight_kg"], 2),
                    "downwash_gradient": round(a["downwash_grad"], 4),
                    "aft_cg_limit": round(a["xcg-normal"], 4),
                    "position_in_wake": round(position_in_wake(parts, case["sizing"]), 4),
                    "rudder_in_clean_air": None if rudder is None else round(rudder, 4),
                }
            )
    return rows


def geometry_check() -> dict[str, Any]:
    """The largest difference between the drawing and the sizes, over all aircraft and tail types."""
    largest: dict[str, float] = {}
    cases = 0
    for aircraft in AIRCRAFT:
        for _, _, case in tail_cases(aircraft.folder):
            cases += 1
            for quantity, (drawn, sized) in compare(surfaces(case["surfaces"]), case["sizing"]).items():
                largest[quantity] = max(largest.get(quantity, 0.0), abs(drawn / sized - 1) if sized else abs(drawn))
    return {"cases": cases, "largest_relative_difference": {k: round(v, 6) for k, v in largest.items()}}


def lattice_check() -> dict[str, Any]:
    return {
        aircraft.folder: {
            quantity: {"application": round(own, 4), "vortex_lattice": round(lattice, 4)}
            for quantity, (own, lattice) in vortex_lattice.check(aircraft.read("sizing.json")).items()
        }
        for aircraft in AIRCRAFT
    }


def xfoil_check() -> dict[str, Any]:
    """The application's XFOIL analysis of airfoils that were measured in a wind tunnel."""
    calculated = json.loads((BUILD / "xfoil-check" / "xfoil-check.json").read_text())
    return {
        airfoil: {
            "application": calculated[airfoil.lower()],
            "wind_tunnel": {"cl_max": lift, "stall_angle": angle},
        }
        for airfoil, (lift, angle) in WIND_TUNNEL.items()
    }


def main() -> None:
    for aircraft in AIRCRAFT:
        source, target = BUILD / aircraft.folder, aircraft.results
        target.mkdir(parents=True, exist_ok=True)
        for name in ("sizing.json", "sections.json", "surfaces.json", "q3d-input.m"):
            shutil.copy(source / name, target / name)
        for pdf in sorted(source.glob("*.pdf")):
            compress(pdf, target / pdf.name)
        parts = read_surfaces(target / "surfaces.json")
        cad.write_iges(parts.values(), target / "model.igs")
        shape = cad.model(parts.values())
        cad.mesh(shape, tolerance=0.0004 * aircraft.read("sizing.json")["geometry"]["total-span"])
        cad.write_stl(shape, target / "model.stl")
        print(f"{aircraft.name}: {len(parts)} surfaces")

    write_json(RESULTS / "tail-types.json", {aircraft.folder: tail_study(aircraft.folder) for aircraft in AIRCRAFT})
    drawn = {
        TAIL_TYPES[tail]: [s for s in case["surfaces"] if s["name"].startswith("tail-assembly")]
        for tail, stagger, case in tail_cases(SHOWN)
        if stagger == 0
    }
    (RESULTS / SHOWN / "tails.json").write_text(json.dumps(drawn) + "\n")
    checks = {"geometry": geometry_check(), "vortex_lattice": lattice_check(), "xfoil": xfoil_check()}
    write_json(RESULTS / "checks.json", checks)
    for quantity, difference in checks["geometry"]["largest_relative_difference"].items():
        print(f"{quantity:45s}{100 * difference:8.3f} %")


if __name__ == "__main__":
    main()
