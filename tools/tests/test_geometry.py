"""The measurements on surfaces whose sizes are known beforehand."""

import numpy as np
import pytest

from geometry import RUDDER, Panel, Profile, Surface, Wake, mean_profile, panel, planform, rudder_outside


def profile(across: float, leading: float, chord: float, *, up: float = 0.0, thickness: float = 0.1) -> Profile:
    return Profile(np.array([across, leading, up]), np.array([across, leading + chord, up]), thickness)


def test_a_trapezoid_has_the_area_and_the_chord_of_the_textbook() -> None:
    root, tip, span, sweep = 4.0, 1.0, 9.0, np.tan(np.radians(30))
    plan = planform([Panel(profile(0, 0, root), profile(span, span * sweep, tip))])
    taper = tip / root
    distance = span / 3 * (1 + 2 * taper) / (1 + taper)
    assert plan.area == pytest.approx(span * (root + tip) / 2)
    assert plan.mac == pytest.approx(2 / 3 * root * (1 + taper + taper**2) / (1 + taper))
    assert plan.distance == pytest.approx(distance)
    assert plan.quarter_chord == pytest.approx([distance, distance * sweep + plan.mac / 4, 0])


def test_two_panels_measure_the_same_as_one() -> None:
    root, tip = profile(0, 0, 4), profile(10, 5, 1)
    middle = profile(4, 2, 4 - 0.4 * 3)
    one, two = planform([Panel(root, tip)]), planform([Panel(root, middle), Panel(middle, tip)])
    assert (two.area, two.mac, two.distance) == pytest.approx((one.area, one.mac, one.distance))
    assert two.quarter_chord == pytest.approx(one.quarter_chord)


def test_dihedral_changes_neither_the_width_nor_the_sweep_across_the_flow() -> None:
    half = Panel(profile(0, 0, 2), profile(3, 5, 2, up=4))
    assert half.width == pytest.approx(5)
    assert half.sweep(0.25) == pytest.approx(45)
    assert abs(half.normal) == pytest.approx([0.8, 0, 0.6])


def test_the_mean_profile_lies_at_the_mean_aerodynamic_chord() -> None:
    half = Panel(profile(0, 0, 4, thickness=0.12), profile(9, 3, 1, thickness=0.08))
    mean = mean_profile(half)
    assert mean.chord == pytest.approx(planform([half]).mac)
    assert 0.08 < mean.thickness < 0.12


def test_the_wake_of_a_tail_covers_the_rudder_above_it() -> None:
    """A rectangular fin above a tail: only the triangle below the lower line of the wake stays in clean air."""
    chord, height, end_of_tail = 10.0, 10.0, 4.0
    fin = Panel(profile(0, 0, chord), profile(0, 0, chord, up=height))
    upper, lower = np.tan(np.radians(60)), np.tan(np.radians(30))
    tail = Wake(np.array([0, 0, 0.0]), np.array([0, end_of_tail, 0.0]), upper, lower)
    middle_of_the_rudder = chord * (1 - RUDDER / 2)
    assert rudder_outside(fin, tail) == pytest.approx(lower * (middle_of_the_rudder - end_of_tail) / height, abs=0.005)
    on_top = Wake(np.array([0, 0, height]), np.array([0, end_of_tail, height]), upper, lower)
    assert rudder_outside(fin, on_top) == 1


def test_the_profiles_are_read_from_a_ruled_surface() -> None:
    """Two diamonds, 10 % and 20 % thick, as a surface of the first degree."""

    def diamond(across: float, leading: float, chord: float, thickness: float) -> list[list[float]]:
        half = thickness * chord / 2
        outline = ((1.0, 0.0), (0.5, half), (0.0, 0.0), (0.5, -half), (1.0, 0.0))
        return [[across, leading + share * chord, height] for share, height in outline]

    control_points = np.array([diamond(0, 0, 4, 0.1), diamond(6, 3, 2, 0.2)]).transpose(1, 0, 2)
    surface = Surface(
        "diamond",
        control_points,
        np.ones(control_points.shape[:2]),
        np.array([0, 0, 1, 1.0]),
        np.array([0, 0, 0.25, 0.5, 0.75, 1, 1]),
        1,
        1,
    )
    half = panel(surface)
    assert (half.inner.chord, half.outer.chord) == pytest.approx((4, 2))
    assert (half.inner.thickness, half.outer.thickness) == pytest.approx((0.1, 0.2))
    assert half.outer.leading_edge == pytest.approx([6, 3, 0])
    assert half.width == pytest.approx(6)
