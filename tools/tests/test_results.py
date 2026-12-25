"""The stored results: they agree with each other, with the inputs and with the independent checks."""

import json
import math

import numpy as np
import pymupdf
import pytest
import pyvista
from scipy.interpolate import BSpline
from scipy.spatial import cKDTree

import cad
import vortex_lattice
from common import AIRCRAFT, RESULTS, ROOT, TAIL_TYPES, Aircraft
from geometry import (
    REAR,
    Surface,
    compare,
    panel,
    planform,
    position_in_wake,
    read_surfaces,
    rudder_in_clean_air,
    surfaces,
)

each_aircraft = pytest.mark.parametrize("aircraft", AIRCRAFT, ids=lambda a: a.folder)
CHECKS = json.loads((RESULTS / "checks.json").read_text())
TAILS = json.loads((RESULTS / "tail-types.json").read_text())


def inputs(aircraft: Aircraft) -> dict[str, float]:
    (path,) = (p for p in (ROOT / "source" / "data").glob("input_*.dat") if p.stem[6:].lower() == aircraft.folder)
    rows = [line.split(";")[0].split() for line in path.read_text(encoding="latin-1").splitlines()]
    return {row[0]: float(row[1]) for row in rows if row}


def test_all_input_files_have_the_same_38_numbers() -> None:
    names = [list(inputs(aircraft)) for aircraft in AIRCRAFT]
    assert len(names[0]) == 38
    assert all(other == names[0] for other in names)


@each_aircraft
def test_the_drawing_has_the_calculated_sizes(aircraft: Aircraft) -> None:
    for quantity, (drawn, sized) in compare(
        read_surfaces(aircraft.results / "surfaces.json"), aircraft.read("sizing.json")
    ).items():
        assert drawn == pytest.approx(sized, rel=2e-3, abs=1e-6), quantity


def test_the_drawing_has_the_calculated_sizes_with_every_tail_type() -> None:
    assert CHECKS["geometry"]["cases"] == 72
    assert max(CHECKS["geometry"]["largest_relative_difference"].values()) < 2e-3


@each_aircraft
def test_the_tail_has_the_volume_coefficients_for_the_place_of_the_engines(aircraft: Aircraft) -> None:
    g = aircraft.read("sizing.json")["geometry"]
    horizontal, vertical = (0.839, 0.086) if inputs(aircraft)["engines_podded_0_mounted_1"] else (1.059, 0.096)
    wing, span, mac = g["total_wing_surface"], g["total-span"], g["c-mac"]
    assert g["s-h"] * g["l-h"] / (wing * mac) == pytest.approx(horizontal, rel=1e-3)
    fins = {4: 2, 5: 4}.get(g["tail-type"], 1)
    assert fins * g["s-v"] * g["l-v"] / (wing * span) == pytest.approx(vertical, rel=1e-3)


def test_the_v_tail_has_the_area_of_both_tails_together() -> None:
    (aircraft,) = (a for a in AIRCRAFT if a.read("sizing.json")["geometry"]["tail-type"] == 3)
    g = aircraft.read("sizing.json")["geometry"]
    assert g["tail_area"] == pytest.approx(g["s-h"] + g["s-v"], rel=1e-6)
    assert g["tail-dihedral"] == pytest.approx(math.degrees(math.atan(math.sqrt(g["s-v"] / g["s-h"]))), rel=1e-6)


@each_aircraft
def test_the_formulas_agree_with_the_vortex_lattice(aircraft: Aircraft) -> None:
    stored = CHECKS["vortex_lattice"][aircraft.folder]
    ratios = {}
    for quantity, (own, lattice) in vortex_lattice.check(aircraft.read("sizing.json")).items():
        assert stored[quantity]["application"] == pytest.approx(own, abs=1e-4)
        assert stored[quantity]["vortex_lattice"] == pytest.approx(lattice, abs=2e-4)
        ratios[quantity] = own / lattice
    assert ratios["lift gradient of the wing"] == pytest.approx(1, abs=0.015)
    assert 0.90 < ratios["lift gradient of the tail"] < 0.97
    assert 1.05 < ratios["downwash gradient at the tail"] < 1.18
    assert 0.37 < stored["aerodynamic centre of the wing [MAC]"]["vortex_lattice"] < 0.43


@each_aircraft
def test_the_reported_maximum_lift_is_the_maximum_of_the_polar(aircraft: Aircraft) -> None:
    for section in aircraft.read("sections.json").values():
        polar = np.array(section["polar"])
        best = polar[:, 1].argmax()
        assert (section["stall_angle"], section["cl_max"]) == pytest.approx(polar[best, :2])
        assert 0 < best < len(polar) - 1  # the lift falls again behind it


def cut(surface: Surface, root: np.ndarray, station: float, root_chord: float) -> np.ndarray:
    """The section of a ruled panel that starts at a station of the leading edge, divided by its chord.

    Its plane stands at a right angle to the leading edge, or as close to that as the panel allows.
    """
    half = panel(surface)
    sweep = math.radians(half.sweep(0))
    along = half.outer.leading_edge - half.inner.leading_edge
    along = (along - REAR * (along @ REAR)) / half.width
    start = root + station * (along + REAR * math.tan(sweep))
    inner_end = abs((half.inner.leading_edge - root) @ along)
    angle = min(sweep, 0.98 * math.atan2(station - inner_end, root_chord - station * math.tan(sweep)))
    normal = math.cos(angle) * along + math.sin(angle) * REAR
    chordwise = math.cos(angle) * REAR - math.sin(angle) * along
    upwards = half.normal * (1 if half.normal[2] >= 0 else -1)

    parameters = np.linspace(surface.v_knots[surface.v_degree], surface.v_knots[-surface.v_degree - 1], 20001)
    inner, outer = (
        BSpline(surface.v_knots, surface.control_points[:, end], surface.v_degree)(parameters) for end in (0, 1)
    )
    share = ((start - inner) @ normal) / ((outer - inner) @ normal)
    points = inner + share[:, None] * (outer - inner) - start
    return np.column_stack([points @ chordwise, points @ upwards]) / (points[0] @ chordwise)


@each_aircraft
def test_xfoil_received_the_sections_of_the_drawing(aircraft: Aircraft) -> None:
    parts = read_surfaces(aircraft.results / "surfaces.json")
    numbers, g = inputs(aircraft), aircraft.read("sizing.json")["geometry"]
    sizes = {
        "wing": ("wing-assembly/wings 0/loft-outer", g["semi-span"], g["c-root"]),
        "tail": ("tail-assembly/wings 0/tail-loft", g["tail-semi-span"], g["tail-c-root"]),
        "fin": ("/fin-loft", g["fin-span"], g["fin-c-root"]),
    }
    for key, section in aircraft.read("sections.json").items():
        end, span, root_chord = sizes[key]
        surface = next(s for name, s in parts.items() if name.endswith(end))
        first = parts["wing-assembly/wings 0/loft-inner"] if key == "wing" else surface
        root = panel(first).inner.leading_edge
        expected = cut(surface, root, numbers["xfoil-spanwisely"] * span, root_chord)
        sent = np.array(section["section"])
        assert cKDTree(expected).query(sent)[0].max() < 2e-3, key
        assert section["thickness"] == pytest.approx(np.ptp(expected[:, 1]), rel=0.01)


@each_aircraft
def test_the_cad_files_hold_the_surfaces(aircraft: Aircraft) -> None:
    parts = read_surfaces(aircraft.results / "surfaces.json").values()
    points = np.concatenate([s.control_points.reshape(-1, 3) for s in parts])
    stl = pyvista.read(aircraft.results / "model.stl").points
    shape = cad.read_iges(aircraft.results / "model.igs")
    cad.mesh(shape, tolerance=20.0)
    meshes = cad.triangles(shape)
    iges = np.concatenate([p for p, _ in meshes]) / cad.MILLIMETRES
    assert len(meshes) == len(parts)
    for file in (stl, iges):
        assert np.ptp(file[:, 0]) == pytest.approx(np.ptp(points[:, 0]), rel=1e-3)
        assert np.ptp(file[:, 1]) == pytest.approx(np.ptp(points[:, 1]), rel=0.01)


@each_aircraft
def test_the_tail_study_contains_the_aircraft_itself(aircraft: Aircraft) -> None:
    sizing = aircraft.read("sizing.json")
    g, rows = sizing["geometry"], TAILS[aircraft.folder]
    assert [row["tail"] for row in rows] == list(TAIL_TYPES)
    row = rows[g["tail-type"]]
    assert row["horizontal_area"] == pytest.approx(g["tail_area"], abs=1e-3)
    assert row["horizontal_arm"] == pytest.approx(g["l-h"], abs=1e-3)
    assert row["horizontal_weight_kg"] == pytest.approx(sizing["analysis"]["ht_weight_kg"], abs=0.01)
    if inputs(aircraft)["stagger_VT"] == 0:
        parts = read_surfaces(aircraft.results / "surfaces.json")
        assert row["position_in_wake"] == pytest.approx(position_in_wake(parts, sizing), abs=1e-3)
        assert row["rudder_in_clean_air"] == pytest.approx(rudder_in_clean_air(parts, sizing), abs=1e-3)


def test_the_six_tails_of_the_747_are_drawn_with_the_areas_of_the_study() -> None:
    drawn = json.loads((RESULTS / "boeing_747" / "tails.json").read_text())
    for row in TAILS["boeing_747"]:
        records = [r for r in drawn[row["tail"]] if r["name"].endswith("/tail-loft")]
        area = sum(planform([panel(s)]).area for s in surfaces(records).values())
        assert area == pytest.approx(row["horizontal_area"], rel=1e-3)


@each_aircraft
def test_the_reports_are_complete(aircraft: Aircraft) -> None:
    v_tail = aircraft.read("sizing.json")["geometry"]["tail-type"] == 3
    names = {"three-view.pdf", "xfoil-wing.pdf", "xfoil-tail.pdf"} | (set() if v_tail else {"xfoil-fin.pdf"})
    assert {p.name for p in aircraft.results.glob("*.pdf")} == names
    for name in names:
        with pymupdf.open(aircraft.results / name) as document:
            assert document.page_count > 0
