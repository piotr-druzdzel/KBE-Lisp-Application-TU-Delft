"""An independent check of lift, downwash and the aerodynamic centre: a vortex-lattice method.

The application takes them from handbook formulas. Here the wing and the tail are flat plates covered
with horseshoe vortices, whose strengths follow from the condition that no air flows through the plates.
Compressibility enters through Goethert's rule: the plates are stretched along the flow by 1/beta, solved
as in incompressible flow, and the lift gradient is multiplied by 1/beta.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Any

import numpy as np

Station = tuple[float, float, float]  # distance from the centre line, position of the leading edge, chord
CHORDWISE, SPANWISE = 8, 28


@dataclass(frozen=True)
class Lattice:
    """The end points of the bound vortices, and the points where the flow follows the plate."""

    left: np.ndarray
    right: np.ndarray
    control: np.ndarray


def lattice(stations: Sequence[Station], *, rear: float = 0.0, up: float = 0.0) -> Lattice:
    """Panels on both halves, narrower towards the tip."""
    at, leading, chords = np.array(stations).T
    y = np.unique(np.concatenate([at[-1] * np.sin(np.linspace(0, np.pi / 2, SPANWISE + 1)), at]))
    x, c = np.interp(y, at, leading), np.interp(y, at, chords)
    left, right, control = [], [], []
    for j in range(len(y) - 1):
        for i in range(CHORDWISE):
            bound, middle = (i + 0.25) / CHORDWISE, (i + 0.75) / CHORDWISE
            inner = (x[j] + bound * c[j], y[j])
            outer = (x[j + 1] + bound * c[j + 1], y[j + 1])
            point = ((x[j] + x[j + 1] + middle * (c[j] + c[j + 1])) / 2, (y[j] + y[j + 1]) / 2)
            left += [(*inner, 0.0), (outer[0], -outer[1], 0.0)]
            right += [(*outer, 0.0), (inner[0], -inner[1], 0.0)]
            control += [(*point, 0.0), (point[0], -point[1], 0.0)]
    move = np.array([rear, 0.0, up])
    return Lattice(np.array(left) + move, np.array(right) + move, np.array(control) + move)


def upwash(points: np.ndarray, left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Vertical velocity at every point (row) from every horseshoe vortex of unit strength (column)."""
    a, b = points[:, None] - left[None], points[:, None] - right[None]
    length_a, length_b = np.linalg.norm(a, axis=2), np.linalg.norm(b, axis=2)

    def trailing(r: np.ndarray, length: np.ndarray) -> np.ndarray:
        distance = r[..., 1] ** 2 + r[..., 2] ** 2
        return r[..., 1] * (1 + r[..., 0] / length) / np.where(distance < 1e-12, np.inf, distance)

    cross = np.cross(a, b)
    square = (cross**2).sum(-1)
    along = ((right - left)[None] * (a / length_a[..., None] - b / length_b[..., None])).sum(-1)
    bound = cross[..., 2] * along / np.where(square < 1e-12, np.inf, square)
    return (bound + trailing(b, length_b) - trailing(a, length_a)) / (4 * np.pi)


def circulation(plates: Lattice) -> np.ndarray:
    """Strengths of the vortices at an angle of attack of one radian."""
    return np.linalg.solve(upwash(plates.control, plates.left, plates.right), -np.ones(len(plates.control)))


def lift_gradient(stations: Sequence[Station], mach: float) -> float:
    """Of a flat wing with this planform, per radian."""
    beta = np.sqrt(1 - mach**2)
    plates = lattice([(y, x / beta, c / beta) for y, x, c in stations])
    area = sum((y1 - y0) * (c0 + c1) for (y0, _, c0), (y1, _, c1) in pairwise(stations))
    lift = 2 * circulation(plates) @ (plates.right - plates.left)[:, 1]
    return float(lift / area)  # the stretched area and Goethert's factor cancel


def aerodynamic_centre(stations: Sequence[Station], mach: float) -> float:
    """Distance behind the leading edge of the root at which the moment does not change with the angle of attack."""
    beta = np.sqrt(1 - mach**2)
    plates = lattice([(y, x / beta, c / beta) for y, x, c in stations])
    lift = circulation(plates) * (plates.right - plates.left)[:, 1]
    return float(beta * (lift @ (plates.left + plates.right)[:, 0] / 2) / lift.sum())


def downwash_gradient(
    wing: Sequence[Station], tail: Sequence[Station], mach: float, *, rear: float, up: float
) -> float:
    """Downwash angle over the span of the tail per angle of attack of the wing."""
    beta = np.sqrt(1 - mach**2)
    plates = lattice([(y, x / beta, c / beta) for y, x, c in wing])
    behind = lattice([(y, x / beta, c / beta) for y, x, c in tail], rear=rear / beta, up=up)
    velocity = upwash((behind.left + behind.right) / 2, plates.left, plates.right) @ circulation(plates)
    width = (behind.right - behind.left)[:, 1]
    return float(-(velocity @ width) / width.sum())


def check(sizing: Mapping[str, Any]) -> dict[str, tuple[float, float]]:
    """The application's value and the one of the vortex lattice."""
    g, a = sizing["geometry"], sizing["analysis"]
    wing_slope, tail_slope = np.tan(np.radians(g["sweep"])), np.tan(np.radians(g["tail-sweep"]))
    kink, tip, tail_tip = g["semi-span"] * g["spanwise-position-kink"], g["semi-span"], g["tail-semi-span"]
    wing = [(0.0, 0.0, g["c-root"]), (kink, kink * wing_slope, g["c-kink"]), (tip, tip * wing_slope, g["c-tip"])]
    tail = [(0.0, 0.0, g["tail-c-root"]), (tail_tip, tail_tip * tail_slope, g["tail-c-tip"])]

    # The tail stands where the application puts it: its arm between the quarter-chord points of both mean
    # aerodynamic chords, and its height above the wing at the mean aerodynamic chord of the tail.
    quarter_wing = g["mac_distance_from_root"] * wing_slope + g["c-mac"] / 4
    quarter_tail = g["mac_ht_distance_from_center"] * tail_slope + g["mac_ht"] / 4
    height = g["tail-root-center"][2] - sizing["wing_wake"]["p_le_0"][2]
    height += g["mac_ht_distance_from_center"] * np.sin(np.radians(g["tail-dihedral"]))
    return {
        "lift gradient of the wing": (a["cl-alpha_wing_rad"], lift_gradient(wing, g["mach"])),
        "lift gradient of the tail": (a["cl-alpha_tail_rad"], lift_gradient(tail, g["mach"])),
        "downwash gradient at the tail": (
            a["downwash_grad"],
            downwash_gradient(wing, tail, g["mach"], rear=quarter_wing + g["l-h"] - quarter_tail, up=abs(height)),
        ),
        "aerodynamic centre of the wing [MAC]": (
            0.25,
            float(0.25 + (aerodynamic_centre(wing, g["mach"]) - quarter_wing) / g["c-mac"]),
        ),
    }
