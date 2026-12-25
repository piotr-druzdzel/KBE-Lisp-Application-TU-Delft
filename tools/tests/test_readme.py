"""The numbers in the README are the numbers in results/."""

import json
import re

import pytest

from common import AIRCRAFT, RESULTS, ROOT, Aircraft

README = (ROOT / "README.md").read_text()
TEXT = " ".join(README.split())
CHECKS = json.loads((RESULTS / "checks.json").read_text())
TAILS = json.loads((RESULTS / "tail-types.json").read_text())
NOT_COMPARABLE = {("douglas_dc_10_30", tail) for tail in ("V-tail", "C-tail", "H-tail")}  # its engines move
each_aircraft = pytest.mark.parametrize("aircraft", AIRCRAFT, ids=lambda a: a.folder)


def row(name: str, columns: int) -> list[str]:
    """The cells of the table row that starts with this name, in the table with this many columns."""
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in README.splitlines() if line[:1] == "|"]
    (found,) = (cells for cells in rows if cells[0] == name and len(cells) == columns)
    return found[1:]


def changes(tail: str) -> list[tuple[float, float, float]]:
    """Against the conventional tail: area in per cent, limit of the centre of gravity in % MAC; and the height."""
    result = []
    for folder, rows in TAILS.items():
        if (folder, tail) in NOT_COMPARABLE:
            continue
        own, base = (next(r for r in rows if r["tail"] == name) for name in (tail, "Conventional"))
        area = (own["horizontal_area"] + own["vertical_area"]) / (base["horizontal_area"] + base["vertical_area"])
        moved = own["aft_cg_limit"] - base["aft_cg_limit"]
        result.append((100 * (area - 1), 100 * moved, own["position_in_wake"]))
    return result


@each_aircraft
def test_the_table_of_sizes(aircraft: Aircraft) -> None:
    sizing = aircraft.read("sizing.json")
    g, a = sizing["geometry"], sizing["analysis"]
    v_tail = g["tail-type"] == 3
    assert row(aircraft.name, 6) == [
        f"{g['total_wing_surface']:.1f}",
        f"{'V-tail: ' if v_tail else ''}{g['tail_area']:.1f}, {g['l-h']:.1f}",
        "none" if v_tail else f"{g['s-v']:.1f}, {g['l-v']:.1f}",
        f"{100 * a['x_ac_normal']:.0f}",
        f"{100 * a['xcg-normal']:.0f}",
    ]


@each_aircraft
def test_the_table_of_sections(aircraft: Aircraft) -> None:
    sections = aircraft.read("sections.json")
    assert row(aircraft.name, 4) == [
        f"{100 * s['thickness']:.1f} %, {s['cl_max']:.2f} at {s['stall_angle']:.1f}°" if s else "none"
        for s in (sections.get(key) for key in ("wing", "tail", "fin"))
    ]


@pytest.mark.parametrize(
    ("folder", "wing", "horizontal", "vertical"),
    [("boeing_747", 511, 136.6, 77.1), ("douglas_dc_10_30", 367.7, 124.3, 56.21), ("embraer_145", 51.18, 11.2, 7.2)],
)
def test_the_table_of_real_tails(folder: str, wing: float, horizontal: float, vertical: float) -> None:
    aircraft = next(a for a in AIRCRAFT if a.folder == folder)
    g = aircraft.read("sizing.json")["geometry"]
    own = g["total_wing_surface"]
    shares = (g["s-h"] / own, horizontal / wing, g["s-v"] / own, vertical / wing)
    assert row(aircraft.name, 5) == [f"{100 * share:.0f} %" for share in shares]


def test_the_findings_about_the_tail_types() -> None:
    areas, moves, heights = zip(*changes("T-tail"), strict=True)
    assert f"saves {-max(areas):.0f} % to {-min(areas):.0f} % of the tail area" in TEXT
    assert f"gravity aft by {min(moves):.0f} % to {max(moves):.0f} % of the MAC" in TEXT
    assert min(heights) > 0 and max(heights) < 1  # inside the wake on all six aircraft
    assert max(height for _, _, height in changes("Conventional")) < 0.15
    v_tail = [area for area, _, _ in changes("V-tail")]
    assert f"changes by \N{MINUS SIGN}{-min(v_tail):.0f} % to +{max(v_tail):.0f} %" in TEXT
    several = [area for tail in ("C-tail", "H-tail") for area, _, _ in changes(tail)]
    assert f"C- and H-tails save {-max(several):.0f} % to {-min(several):.0f} %" in TEXT


def test_the_findings_about_the_sections() -> None:
    sections = {a.folder: a.read("sections.json") for a in AIRCRAFT}
    later = [s["tail"]["stall_angle"] - s["wing"]["stall_angle"] for s in sections.values()]
    assert f"on all six aircraft, by {min(later):.0f}° to {max(later):.0f}°" in TEXT
    for key in ("wing", "tail", "fin"):
        polars = sorted(
            (s[key]["thickness"], s[key]["cl_max"], s[key]["stall_angle"]) for s in sections.values() if key in s
        )
        thin = [p for p in polars if p[0] < 0.11]
        assert thin == sorted(thin, key=lambda p: p[1]), "more thickness, more lift"
        assert [p[2] for p in thin] == sorted(p[2] for p in thin), "more thickness, later stall"
    thick = sections["embraer_145"]["fin"]
    assert all(thick["cl_max"] < sections[f]["fin"]["cl_max"] for f in ("douglas_dc_10_30", "antonov_148"))


def test_the_checks() -> None:
    geometry = CHECKS["geometry"]["largest_relative_difference"]
    assert f"{len(geometry)} sizes" in TEXT
    assert f"equal within {100 * max(geometry.values()):.2f} %" in TEXT
    lattice = CHECKS["vortex_lattice"].values()

    def ratios(quantity: str) -> list[float]:
        return [100 * (c[quantity]["application"] / c[quantity]["vortex_lattice"] - 1) for c in lattice]

    assert f"within {max(map(abs, ratios('lift gradient of the wing'))):.1f} % |" in TEXT
    tail, downwash = ratios("lift gradient of the tail"), ratios("downwash gradient at the tail")
    assert f"{-max(tail):.0f} % to {-min(tail):.0f} % lower" in TEXT
    assert f"{min(downwash):.0f} % to {max(downwash):.0f} % higher" in TEXT
    centres = [100 * c["aerodynamic centre of the wing [MAC]"]["vortex_lattice"] for c in lattice]
    assert f"puts it at {min(centres):.0f} % to {max(centres):.0f} %" in TEXT


def test_the_size_of_the_application() -> None:
    names = ("diagram", "profile-curv", "example_xfoil", "xfoil-analysis-polar", "xfoil-analysis-pointBL")
    course = {*(f"{name}.lisp" for name in names), "analysis-coordinate-writer.lisp"}
    own = [p for p in (ROOT / "source").glob("*.lisp") if p.name not in course]
    lines = sum(len(p.read_bytes().splitlines()) for p in own)
    assert f"About {round(lines, -2):,} lines of Lisp" in TEXT


def test_the_links_lead_to_files() -> None:
    targets = re.findall(r"\]\((?!https?://|#)([^)]+)\)", README)
    assert len(targets) > 40
    assert [t for t in targets if not (ROOT / t).exists()] == []
