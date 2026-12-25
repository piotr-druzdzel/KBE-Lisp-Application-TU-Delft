"""The lattice on wings with a known answer."""

import numpy as np
import pytest

from vortex_lattice import Station, aerodynamic_centre, downwash_gradient, lift_gradient


def rectangle(aspect_ratio: float) -> list[Station]:
    return [(0.0, 0.0, 1.0), (aspect_ratio / 2, 0.0, 1.0)]


def ellipse(aspect_ratio: float) -> list[Station]:
    """An elliptical wing with a straight quarter-chord line and a root chord of one."""
    tip = aspect_ratio * np.pi / 8
    at = tip * np.sin(np.linspace(0, np.pi / 2 - 0.02, 25))
    chords = np.sqrt(1 - (at / tip) ** 2)
    return [(float(y), float(-c / 4), float(c)) for y, c in zip(at, chords, strict=True)]


def test_an_elliptical_wing_follows_the_lifting_line() -> None:
    assert lift_gradient(ellipse(12), 0.0) == pytest.approx(2 * np.pi / (1 + 2 / 12), rel=0.03)


def test_a_slender_wing_has_the_lift_of_slender_wing_theory() -> None:
    aspect_ratio = 0.2
    delta = [(0.0, 0.0, 1.0), (aspect_ratio / 4, 1.0, 0.0)]
    assert lift_gradient(delta, 0.0) == pytest.approx(np.pi * aspect_ratio / 2, rel=0.05)


def test_compressibility_adds_more_lift_to_a_long_wing_than_to_a_short_one() -> None:
    long, short = (lift_gradient(rectangle(a), 0.6) / lift_gradient(rectangle(a), 0.0) for a in (30, 1))
    assert 1.0 < short < long < 1 / np.sqrt(1 - 0.6**2)


def test_the_aerodynamic_centre_of_a_long_straight_wing_is_at_the_quarter_chord() -> None:
    assert aerodynamic_centre(rectangle(20), 0.0) == pytest.approx(0.25, abs=0.005)


def test_the_aerodynamic_centre_of_a_slender_delta_wing_is_at_two_thirds_of_the_root_chord() -> None:
    assert aerodynamic_centre([(0.0, 0.0, 1.0), (0.05, 1.0, 0.0)], 0.0) == pytest.approx(2 / 3, rel=0.03)


def test_far_behind_an_elliptical_wing_the_downwash_is_twice_that_at_the_wing() -> None:
    aspect_ratio = 8
    wing, tail = ellipse(aspect_ratio), [(0.0, 0.0, 0.1), (0.2, 0.0, 0.1)]
    far = downwash_gradient(wing, tail, 0.0, rear=200.0, up=0.0)
    assert far == pytest.approx(2 * lift_gradient(wing, 0.0) / (np.pi * aspect_ratio), rel=0.05)
