"""The numbers in the README are the numbers in results/."""

import json
import re
from math import atan, cos, degrees, radians, tan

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


def changes(tail: str) -> dict[str, list[float]]:
    """Against the conventional tail: areas and weights in per cent, limit of the centre of gravity in % MAC."""
    result: dict[str, list[float]] = {key: [] for key in ("area", "weight", "fin weight", "limit")}
    for folder, rows in TAILS.items():
        if (folder, tail) in NOT_COMPARABLE:
            continue
        own, base = (next(r for r in rows if r["tail"] == name) for name in (tail, "Conventional"))
        for key, quantity in (("area", "area"), ("weight", "weight_kg")):
            whole = [r[f"horizontal_{quantity}"] + r[f"vertical_{quantity}"] for r in (own, base)]
            result[key].append(100 * (whole[0] / whole[1] - 1))
        result["fin weight"].append(100 * (own["vertical_weight_kg"] / base["vertical_weight_kg"] - 1))
        result["limit"].append(100 * (own["aft_cg_limit"] - base["aft_cg_limit"]))
    return result


def of_tail(tail: str, quantity: str) -> dict[str, float]:
    """One quantity of the study by aircraft."""
    return {folder: next(r[quantity] for r in rows if r["tail"] == tail) for folder, rows in TAILS.items()}


def reach(values: list[float], *, signs: bool = False) -> str:
    """From the smallest to the largest value, as the README writes it."""
    first, last = (f"{v:{'+' if signs else ''}.0f} %" for v in (min(values), max(values)))
    return f"{first} to {last}".replace("-", "\N{MINUS SIGN}")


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


def test_the_tail_arms_and_coefficients_of_the_real_aircraft() -> None:
    real = {"boeing_747": (0.887, 32.5), "douglas_dc_10_30": (0.780, 19.8)}  # Jenkinson, tables 3 and 6
    own = {a.folder: a.read("sizing.json")["geometry"] for a in AIRCRAFT if a.folder in real}
    (coefficient,) = {g["v-h"] for g in own.values()}
    assert f"({coefficient:.2f} against {' and '.join(f'{c:.2f}' for c, _ in real.values())})" in TEXT
    arms = [f"{own[folder]['l-h']:.1f} m against {arm} m" for folder, (_, arm) in real.items()]
    assert ", and ".join(arms) in TEXT


def test_the_t_tail() -> None:
    change, heights = changes("T-tail"), of_tail("T-tail", "position_in_wake")
    assert f"saves {reach([-area for area in change['area']])} of the tail area" in TEXT
    (heavier,) = {round(weight) for weight in change["fin weight"]}
    assert f"gets {heavier} % heavier: the whole tail changes by {reach(change['weight'], signs=True)}" in TEXT
    assert f"further aft**, by {reach(change['limit'])} of the MAC" in TEXT
    assert min(heights.values()) > 0 and max(heights.values()) == heights["cessna_citation"] < 1  # in the wake


def test_the_wakes_at_the_other_tails() -> None:
    low = of_tail("Conventional", "position_in_wake")
    entering = {folder for folder, height in low.items() if height > 0}
    assert entering == {"cessna_citation", "cirrus_sf50"} and max(low.values()) < 0.15
    rudders = {
        tail: [100 * share for share in of_tail(tail, "rudder_in_clean_air").values()]
        for tail in ("Conventional", "T-tail", "Cruciform")
    }
    assert f"A T-tail leaves {reach(rudders['T-tail'])} in clean air" in TEXT
    assert f"a cruciform tail {reach(rudders['Cruciform'])}" in TEXT
    assert "a conventional tail on these models less than 1 %" in TEXT and max(rudders["Conventional"]) < 1


def test_the_v_c_and_h_tail() -> None:
    v_tail, c_tail, h_tail = (changes(tail) for tail in ("V-tail", "C-tail", "H-tail"))
    assert f"The total changes by {reach(v_tail['area'], signs=True)}" in TEXT
    assert f"C- and H-tails need {reach([-area for area in c_tail['area'] + h_tail['area']])} less area" in TEXT
    assert f"a C-tail comes out {reach(c_tail['weight'])} and an H-tail {reach(h_tail['weight'])} heavier" in TEXT


def test_the_findings_about_the_sections() -> None:
    sections = {a.folder: a.read("sections.json") for a in AIRCRAFT}
    for key in ("wing", "tail", "fin"):
        polars = sorted(
            (s[key]["thickness"], s[key]["cl_max"], s[key]["stall_angle"]) for s in sections.values() if key in s
        )
        thin = [p for p in polars if p[0] < 0.11]
        assert thin == sorted(thin, key=lambda p: p[1]), "more thickness, more lift"
        assert [p[2] for p in thin] == sorted(p[2] for p in thin), "more thickness, later stall"
    thick = sections["embraer_145"]["fin"]
    assert all(thick["cl_max"] < sections[f]["fin"]["cl_max"] for f in ("douglas_dc_10_30", "antonov_148"))


def test_the_tail_stalls_after_the_wing() -> None:
    lead, lead_in_flight, downwash = [], [], []
    for aircraft in AIRCRAFT:
        sizing, sections = aircraft.read("sizing.json"), aircraft.read("sections.json")
        sweeps = {"wing": sizing["geometry"]["sweep"], "tail": sizing["geometry"]["tail-sweep"]}
        angles = {key: sections[key]["stall_angle"] for key in sweeps}
        in_flight = {key: degrees(atan(tan(radians(angles[key])) * cos(radians(sweeps[key])))) for key in sweeps}
        assert sweeps["tail"] - sweeps["wing"] == pytest.approx(10)
        lead.append(angles["tail"] - angles["wing"])
        lead_in_flight.append(in_flight["tail"] - in_flight["wing"])
        downwash.append(sizing["analysis"]["downwash_grad"] * in_flight["wing"])

    def angles_of(values: list[float]) -> str:
        return f"{min(values):.0f}° to {max(values):.0f}°"

    assert f"The tail section stalls {angles_of(lead)} later than the wing section" in TEXT
    assert f"the lead shrinks to {angles_of(lead_in_flight)}" in TEXT
    assert f"takes about {angles_of(downwash)} off the angle at the tail" in TEXT


def test_the_maximum_lift_against_the_wind_tunnel() -> None:
    lifts = {name: (c["application"]["cl_max"], c["wind_tunnel"]["cl_max"]) for name, c in CHECKS["xfoil"].items()}
    thinnest, *others = sorted((100 * (own / measured - 1) for own, measured in lifts.values()), reverse=True)
    assert len(lifts) == 8 and thinnest == pytest.approx(100 * (lifts["NACA 0006"][0] / lifts["NACA 0006"][1] - 1))
    assert f"{reach(others)} higher, {thinnest:.0f} % for the thinnest" in TEXT
    assert f"finds {reach(others)} more maximum lift than the measurement, and {thinnest:.0f} % more" in TEXT
    for method in (0, 1):  # the same trend: up to 12 % thickness more lift, beyond it less
        for family, order in (
            ("NACA 00", ("06", "09")),
            ("NACA 14", ("08", "10", "12")),
            ("NACA 24", ("18", "15", "12")),
        ):
            values = [lifts[family + thickness][method] for thickness in order]
            assert values == sorted(values)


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
