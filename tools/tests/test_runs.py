"""The runs in build/ (make runs) against the stored results. Without build/ there is nothing to compare.

The sizes and the drawings have to be the same. XFOIL iterates to a tolerance and behaves slightly differently on
another processor, most of all behind the maximum lift, so its results may differ by a small amount.
"""

import json
import re

import numpy as np
import pytest

import collect
from common import AIRCRAFT, BUILD, RESULTS, Aircraft

pytestmark = pytest.mark.skipif(not BUILD.exists(), reason="the application has not run here")
each_aircraft = pytest.mark.parametrize("aircraft", AIRCRAFT, ids=lambda a: a.folder)
NUMBER = re.compile(r"-?\d+\.?\d*(?:[eE][-+]?\d+)?")


def numbers(data: object) -> list[float]:
    """All numbers of nested lists and dictionaries, in their order."""
    if isinstance(data, dict):
        return [n for key in sorted(data) for n in numbers(data[key])]
    if isinstance(data, list):
        return [n for item in data for n in numbers(item)]
    return [float(data)] if isinstance(data, int | float) else []


@each_aircraft
@pytest.mark.parametrize("name", ["sizing.json", "surfaces.json"])
def test_same_sizes_and_surfaces(aircraft: Aircraft, name: str) -> None:
    new, stored = json.loads((BUILD / aircraft.folder / name).read_text()), aircraft.read(name)
    np.testing.assert_allclose(numbers(new), numbers(stored), rtol=1e-4, atol=1e-4)


@each_aircraft
def test_same_input_for_q3d(aircraft: Aircraft) -> None:
    new, stored = ((folder / "q3d-input.m").read_text() for folder in (BUILD / aircraft.folder, aircraft.results))
    assert NUMBER.sub("#", new) == NUMBER.sub("#", stored)
    np.testing.assert_allclose(*([float(n) for n in NUMBER.findall(text)] for text in (new, stored)), atol=1e-3)


@each_aircraft
def test_same_sections_and_maximum_lift(aircraft: Aircraft) -> None:
    new = json.loads((BUILD / aircraft.folder / "sections.json").read_text())
    stored = aircraft.read("sections.json")
    assert new.keys() == stored.keys()
    for key, section in new.items():
        np.testing.assert_allclose(section["section"], stored[key]["section"], atol=1e-4)
        assert section["cl_max"] == pytest.approx(stored[key]["cl_max"], abs=0.03), key
        assert section["stall_angle"] == pytest.approx(stored[key]["stall_angle"], abs=1.0), key


@each_aircraft
def test_same_tail_study(aircraft: Aircraft) -> None:
    stored = json.loads((RESULTS / "tail-types.json").read_text())[aircraft.folder]
    np.testing.assert_allclose(numbers(collect.tail_study(aircraft.folder)), numbers(stored), atol=1e-3)


def test_same_maximum_lift_of_the_measured_airfoils() -> None:
    stored = json.loads((RESULTS / "checks.json").read_text())["xfoil"]
    new = collect.xfoil_check()
    assert new.keys() == stored.keys()
    for airfoil, values in new.items():
        for key, tolerance in (("cl_max", 0.03), ("stall_angle", 1.0)):
            assert values["application"][key] == pytest.approx(stored[airfoil]["application"][key], abs=tolerance)


def test_same_agreement_of_the_drawings_with_the_sizes() -> None:
    check = collect.geometry_check()
    assert check["cases"] == 72
    assert max(check["largest_relative_difference"].values()) < 2e-3
