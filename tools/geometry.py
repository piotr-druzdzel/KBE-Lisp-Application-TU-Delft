"""The surfaces the application draws: reading them, and measuring what the sizing calls by name.

A wing, a tail and a fin are made of ruled panels. Each panel is a B-spline surface between the
profiles at its two ends, so areas, chords, sweep and thickness follow from these two profiles.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.interpolate import BSpline

REAR = np.array([0.0, 1.0, 0.0])
FINS = {0: 1, 1: 1, 2: 1, 3: 0, 4: 2, 5: 4}  # by tail type; a V-tail has none
RUDDER = 0.3  # the rear part of the fin's chord that counts as the rudder


@dataclass(frozen=True)
class Surface:
    name: str
    control_points: np.ndarray
    weights: np.ndarray
    u_knots: np.ndarray
    v_knots: np.ndarray
    u_degree: int
    v_degree: int


def surfaces(records: Sequence[Mapping[str, Any]]) -> dict[str, Surface]:
    return {
        r["name"]: Surface(
            r["name"],
            *(np.array(r[key], dtype=float) for key in ("control_points", "weights", "u_knots", "v_knots")),
            r["u_degree"],
            r["v_degree"],
        )
        for r in records
    }


def read_surfaces(path: Path) -> dict[str, Surface]:
    return surfaces(json.loads(path.read_text()))


@dataclass(frozen=True)
class Profile:
    leading_edge: np.ndarray
    trailing_edge: np.ndarray
    thickness: float  # as a fraction of the chord

    @property
    def chord(self) -> float:
        return float(np.linalg.norm(self.trailing_edge - self.leading_edge))

    def at(self, fraction: float | np.ndarray) -> np.ndarray:
        """The point at a fraction of the chord, or the points at several fractions."""
        return self.leading_edge + np.multiply.outer(fraction, self.trailing_edge - self.leading_edge)


@dataclass(frozen=True)
class Panel:
    inner: Profile
    outer: Profile

    @property
    def width(self) -> float:
        """The distance between the two profiles, across the flow."""
        step = self.outer.leading_edge - self.inner.leading_edge
        return float(np.linalg.norm(step - REAR * (step @ REAR)))

    @property
    def normal(self) -> np.ndarray:
        step = self.outer.leading_edge - self.inner.leading_edge
        normal = np.cross(step, REAR)
        return normal / np.linalg.norm(normal)

    def sweep(self, fraction: float) -> float:
        """Sweep in degrees of the line at a fraction of the chord."""
        step = self.outer.at(fraction) - self.inner.at(fraction)
        return float(np.degrees(np.arctan2(step[1], np.hypot(step[0], step[2]))))


def panel(surface: Surface) -> Panel:
    """The two profiles of a ruled panel. They run from the trailing edge around the nose and back."""
    knots, degree = surface.v_knots, surface.v_degree
    parameters = np.linspace(knots[degree], knots[-degree - 1], 4001)
    ends = []
    for control_points in (surface.control_points[:, 0], surface.control_points[:, 1]):
        points = BSpline(knots, control_points, degree)(parameters)
        trailing = (points[0] + points[-1]) / 2
        leading = points[np.linalg.norm(points - trailing, axis=1).argmax()]
        chord = np.linalg.norm(trailing - leading)
        along = (trailing - leading) / chord
        offsets = points - leading
        offsets = offsets - np.outer(offsets @ along, along)
        across = offsets[np.linalg.norm(offsets, axis=1).argmax()]
        ends.append(Profile(leading, trailing, float(np.ptp(offsets @ across) / np.linalg.norm(across) / chord)))
    return Panel(*ends)


@dataclass(frozen=True)
class Planform:
    area: float
    mac: float  # mean aerodynamic chord
    quarter_chord: np.ndarray  # the quarter-chord point of the mean aerodynamic chord
    distance: float  # of the mean aerodynamic chord from the root, along the surface


def planform(panels: Sequence[Panel]) -> Planform:
    """Integrates over the panels, from the root to the tip."""
    nodes, weights = np.polynomial.legendre.leggauss(4)
    area = mac = distance = start = 0.0
    quarter_chord = np.zeros(3)
    for p in panels:
        for node, weight in zip((nodes + 1) / 2, weights / 2, strict=True):
            chord = p.inner.chord + (p.outer.chord - p.inner.chord) * node
            strip = chord * p.width * weight
            area += strip
            mac += chord * strip
            quarter_chord += strip * (p.inner.at(0.25) * (1 - node) + p.outer.at(0.25) * node)
            distance += strip * (start + p.width * node)
        start += p.width
    return Planform(area, mac / area, quarter_chord / area, distance / area)


def compare(parts: Mapping[str, Surface], sizing: Mapping[str, Any]) -> dict[str, tuple[float, float]]:
    """What the drawing measures and what the application sized it for, quantity by quantity."""
    g, a = sizing["geometry"], sizing["analysis"]
    wing = [panel(parts[f"wing-assembly/wings 0/loft-{name}"]) for name in ("inner", "outer")]
    tail = [panel(s) for name, s in parts.items() if name.endswith("/tail-loft")]
    fins = [panel(s) for name, s in parts.items() if name.endswith("/fin-loft")]
    w, tails, fin_plans = planform(wing), [planform([p]) for p in tail], [planform([p]) for p in fins]
    v_tail = g["tail-type"] == 3

    # Areas that work as a horizontal and as a vertical tail: all of it, or the shares of an inclined surface.
    tail_area = sum(t.area for t in tails)
    horizontal = sum(t.area * p.normal[2] ** 2 for t, p in zip(tails, tail, strict=True)) if v_tail else tail_area
    vertical = (
        sum(t.area * p.normal[0] ** 2 for t, p in zip(tails, tail, strict=True))
        if v_tail
        else sum(f.area for f in fin_plans)
    )
    tail_arm = float(np.mean([t.quarter_chord[1] for t in tails]) - w.quarter_chord[1])
    fin_arm = tail_arm if v_tail else float(np.mean([f.quarter_chord[1] for f in fin_plans]) - w.quarter_chord[1])

    nose = parts["nose-fuselage/loft"].control_points[..., 1].min()
    at_fuselage = g["fuselage_radius"] / abs(wing[0].outer.leading_edge[0] - wing[0].inner.leading_edge[0])
    wing_at_fuselage = wing[0].inner.leading_edge[1] * (1 - at_fuselage) + wing[0].outer.leading_edge[1] * at_fuselage
    mac_leading_edge = w.quarter_chord[1] - w.mac / 4
    whole_wing = Panel(wing[0].inner, wing[1].outer)

    result = {
        "wing area": (2 * w.area, g["total_wing_surface"]),
        "wing MAC": (w.mac, g["c-mac"]),
        "distance of the wing's MAC from the root": (w.distance, g["mac_distance_from_root"]),
        "wing thickness at the tip / at the root": (wing[1].outer.thickness / wing[0].inner.thickness, 1.0),
        "wing thickness": (wing[0].inner.thickness, g["thickness"] / g["c-root"]),
        "wing half-chord sweep": (whole_wing.sweep(0.5), a["wing-sweep_050_deg"]),
        "tail area": (tail_area, g["tail_area"]),
        "tail arm": (tail_arm, g["l-h"]),
        "tail volume coefficient": (horizontal * tail_arm / (2 * w.area * w.mac), g["v-h"]),
        "tail thickness at the tip / at the root": (tail[0].outer.thickness / tail[0].inner.thickness, 1.0),
        "tail quarter-chord sweep": (tail[0].sweep(0.25), a["tail-sweep_025_deg"]),
        "tail half-chord sweep": (tail[0].sweep(0.5), a["tail-sweep_050_deg"]),
        "number of fins": (len(fins), FINS[g["tail-type"]]),
        "fin arm": (fin_arm, g["l-v"]),
        "fin volume coefficient": (vertical * fin_arm / (2 * w.area * g["total-span"]), g["v-v"]),
        "distance from the nose to the wing": (wing_at_fuselage - nose, a["l_fn"]),
        "aerodynamic centre": ((a["ac"][1] - mac_leading_edge) / w.mac, a["x_ac_normal"]),
        "centre-of-gravity limit": ((a["cg"][1] - mac_leading_edge) / w.mac, a["xcg-normal"]),
    }
    if fins:
        result["area of one fin"] = (fin_plans[0].area, g["s-v"])
        result["fin MAC"] = (fin_plans[0].mac, g["mac_vt"])
        result["fin thickness at the tip / at the root"] = (fins[0].outer.thickness / fins[0].inner.thickness, 1.0)
    return result


@dataclass(frozen=True)
class Wake:
    """The wake of a stalled wing or tail at one distance from the centre line, seen from the side.

    It lies between two lines that rise towards the rear, from the leading and from the trailing edge.
    """

    leading_edge: np.ndarray
    trailing_edge: np.ndarray
    upper_slope: float
    lower_slope: float

    def limits(self, rear: float | np.ndarray) -> tuple[Any, Any]:
        """The heights of the lower and the upper boundary at a position along the fuselage."""
        return (
            self.trailing_edge[2] + self.lower_slope * (rear - self.trailing_edge[1]),
            self.leading_edge[2] + self.upper_slope * (rear - self.leading_edge[1]),
        )


def slope(start: np.ndarray, end: np.ndarray) -> float:
    step = end - start
    return float(step[2] / step[1])


def wake(sizing: Mapping[str, Any], distance: float) -> Wake:
    """The wake of the stalled wing."""
    points = {name: np.array(value) for name, value in sizing["wing_wake"].items()}
    root, tip, rear_root, rear_tip = (points[name] for name in ("p_le_0", "p_le_1", "p_te_2", "p_te_4"))
    kink = sizing["geometry"]["spanwise-position-kink"]
    rear_kink = rear_root + kink * (tip - root) * [1, 0, 1]  # the trailing edge is straight up to the kink
    share = distance / abs(tip[0])
    if share < kink:
        trailing_edge = rear_root + share / kink * (rear_kink - rear_root)
    else:
        trailing_edge = rear_kink + (share - kink) / (1 - kink) * (rear_tip - rear_kink)
    slopes = slope(root, points["p_ew_0"]), slope(rear_root, points["p_ew_2"])
    return Wake(root + share * (tip - root), trailing_edge, *slopes)


def mean_profile(half: Panel) -> Profile:
    """The profile of a panel at its mean aerodynamic chord."""
    share = planform([half]).distance / half.width
    ends = (half.inner, half.outer)
    leading, trailing = (ends[0].at(fraction) * (1 - share) + ends[1].at(fraction) * share for fraction in (0.0, 1.0))
    return Profile(leading, trailing, half.inner.thickness * (1 - share) + half.outer.thickness * share)


def position_in_wake(parts: Mapping[str, Surface], sizing: Mapping[str, Any]) -> float:
    """Height of the horizontal tail in the wake: 0 at the lower and 1 at the upper boundary."""
    profile = mean_profile(panel(parts["tail-assembly/wings 0/tail-loft"]))
    point = profile.at(0.25)
    lower, upper = wake(sizing, abs(point[0])).limits(point[1])
    return float((point[2] - lower) / (upper - lower))


def rudder_outside(fin: Panel, tail: Wake) -> float:
    """The share of the rudder outside the wake of the horizontal tail."""
    steps = (np.arange(200) + 0.5) / 200
    up, along = steps[:, None], 1 - RUDDER * steps
    points = fin.inner.at(along) * (1 - up)[..., None] + fin.outer.at(along) * up[..., None]
    rear, height = points[..., 1], points[..., 2]
    lower, upper = tail.limits(rear)
    behind = (rear > tail.leading_edge[1]) & (height > tail.leading_edge[2])  # the wake begins at the tail
    area = np.broadcast_to(fin.inner.chord * (1 - up) + fin.outer.chord * up, rear.shape)
    return float(1 - area[behind & (height > lower) & (height < upper)].sum() / area.sum())


def rudder_in_clean_air(parts: Mapping[str, Surface], sizing: Mapping[str, Any]) -> float | None:
    """The share of the rudder outside the wake of the horizontal tail in a spin, when the air comes from below.

    Only for a fin in the middle of the aircraft; the fins of a C- and an H-tail stand at the tips of the tail.
    """
    fin = parts.get("tail-assembly/fin/fin-loft")
    if fin is None:
        return None
    leading, leading_end, trailing, trailing_end = (
        np.array(sizing["tail_wake"][name]) for name in ("pt_le_0", "pt_ew_0", "pt_te_2", "pt_ew_2")
    )
    slopes = slope(leading, leading_end), slope(trailing, trailing_end)
    return rudder_outside(panel(fin), Wake(leading, trailing, *slopes))
