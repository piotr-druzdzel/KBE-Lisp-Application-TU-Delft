"""The pictures of the README, drawn from results/.

uv run python figures.py
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pymupdf
import pyvista as pv
from matplotlib.axes import Axes
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image, ImageChops

import cad
from common import AIRCRAFT, AXIS, BLUE, GRID, IMAGES, INK, MUTED, PARTS, RESULTS, TAIL_TYPES, Aircraft, part
from geometry import mean_profile, panel, read_surfaces, surfaces, wake

SHOWN = AIRCRAFT[0]  # the aircraft that is drawn with all its tails
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "figure.dpi": 150,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": MUTED,
    "axes.axisbelow": True,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
}
plt.rcParams.update(STYLE)


@dataclass(frozen=True)
class Piece:
    """One surface as triangles."""

    part: str
    points: np.ndarray
    triangles: np.ndarray


def pieces(parts: dict[str, object], span: float) -> list[Piece]:
    shape = cad.model(parts.values())
    cad.mesh(shape, 0.0002 * span, angle=0.2)
    return [Piece(part(name), *mesh) for name, mesh in zip(parts, cad.triangles(shape), strict=True)]


def pieces_of(aircraft: Aircraft) -> list[Piece]:
    return pieces(
        read_surfaces(aircraft.results / "surfaces.json"), aircraft.read("sizing.json")["geometry"]["total-span"]
    )


def render(
    model: Sequence[Piece],
    view: Sequence[float],
    *,
    centre: np.ndarray | None = None,
    height: float | None = None,
) -> Image.Image:
    """A shaded picture; `view` points from the aircraft to the camera.

    With a centre and a height the picture shows that part of the model, without them all of it.
    """
    plotter = pv.Plotter(off_screen=True, window_size=(1500, 1000))
    plotter.set_background("white")
    for piece in model:
        faces = np.hstack([np.full((len(piece.triangles), 1), 3), piece.triangles]).ravel()
        mesh = pv.PolyData(piece.points, faces).compute_normals(consistent_normals=True, split_vertices=True)
        plotter.add_mesh(
            mesh, color=PARTS[piece.part], smooth_shading=True, specular=0.25, specular_power=15, ambient=0.25
        )
    plotter.enable_anti_aliasing("ssaa")
    every = np.vstack([piece.points for piece in model])
    middle = (every.min(0) + every.max(0)) / 2 if centre is None else centre
    plotter.camera.focal_point = middle
    plotter.camera.position = middle + np.array(view) * np.ptp(every, axis=0).max()
    plotter.camera.up = (0, 0, 1)
    if height is not None:
        plotter.camera.parallel_projection = True
        plotter.camera.parallel_scale = height / 2
        plotter.camera.clipping_range = (0.1, 1000)
    else:
        plotter.reset_camera()
        plotter.camera.zoom(1.4)
    image = Image.fromarray(plotter.screenshot(return_img=True)).convert("RGB")
    plotter.close()
    if height is not None:
        return image
    box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    return image.crop((max(box[0] - 20, 0), max(box[1] - 20, 0), box[2] + 20, box[3] + 20))


def heading(fig: plt.Figure, title: str, text: str) -> None:
    """The title and the lines below it, at the upper left corner."""
    height = fig.get_figheight()
    fig.text(0.012, 1 - 0.12 / height, title, fontsize=13, fontweight="bold", color=INK, va="top")
    fig.text(0.012, 1 - 0.42 / height, text, fontsize=9.5, color=MUTED, va="top", linespacing=1.45)


def save(picture: plt.Figure | Image.Image, name: str) -> None:
    """With 256 colours, which these pictures do not exceed by much, for about a third of the size."""
    if isinstance(picture, plt.Figure):
        picture.canvas.draw()
        image = Image.fromarray(np.asarray(picture.canvas.buffer_rgba())).convert("RGB")
        plt.close(picture)
    else:
        image = picture
    path = IMAGES / f"{name}.png"
    image.quantize(256, dither=Image.Dither.NONE).save(path, optimize=True)
    print(f"{path.name}: {path.stat().st_size // 1000} kB")


def gallery(pictures: Sequence[tuple[Image.Image, str, str]], name: str, title: str, text: str) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.9))
    fig.subplots_adjust(left=0.012, right=0.988, top=0.80, bottom=0.01, wspace=0.06, hspace=0.28)
    for ax, (picture, label, detail) in zip(axes.ravel(), pictures, strict=True):
        ax.imshow(picture)
        ax.set_axis_off()
        ax.set_anchor("C")
        place = ax.get_subplotspec().get_position(fig)
        fig.text(place.x0, place.y1 + 0.038, label, fontsize=11, fontweight="bold", color=INK, va="bottom")
        fig.text(place.x0, place.y1 + 0.012, detail, fontsize=9, color=MUTED, va="bottom")
    heading(fig, title, text)
    save(fig, name)


def paint(ax: Axes, model: Sequence[Piece], across: np.ndarray, up: np.ndarray, *, right: float = 0.0) -> None:
    """The model as a flat drawing; `up` and `across` are the directions of the paper."""
    towards = np.cross(across, up)
    for piece in sorted(model, key=lambda p: (p.points @ towards).mean()):
        flat = np.column_stack([piece.points @ across + right, piece.points @ up])
        colour = PARTS[piece.part]
        ax.add_collection(PolyCollection(flat[piece.triangles], facecolors=colour, edgecolors=colour, linewidths=0.15))


def top_views() -> None:
    fig, ax = plt.subplots(figsize=(12, 5.9))
    fig.subplots_adjust(left=0.012, right=0.988, top=0.83, bottom=0.02)
    left = 0.0
    for aircraft in AIRCRAFT:
        model = pieces_of(aircraft)
        every = np.vstack([piece.points for piece in model])
        span, nose = np.ptp(every[:, 0]), every[:, 1].min()
        paint(ax, model, np.array([-1.0, 0, 0]), np.array([0, -1.0, 0]), right=left + every[:, 0].max())
        geometry = aircraft.read("sizing.json")["geometry"]
        ax.text(
            left + span / 2,
            -nose + 2,
            f"{aircraft.name}\n{geometry['total-span']:g} m",
            ha="center",
            va="bottom",
            color=INK,
            linespacing=1.35,
        )
        left += span + 7
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.set_axis_off()
    heading(
        fig,
        "One program, six aircraft from 12 m to 65 m span",
        "Top views at the same scale, nose up. Wing blue, horizontal tail or V-tail green, fin orange, engines violet.",
    )
    save(fig, "top-views")


def six_tails() -> None:
    parts = read_surfaces(SHOWN.results / "surfaces.json")
    body = {name: s for name, s in parts.items() if not name.startswith("tail-assembly")}
    span = SHOWN.read("sizing.json")["geometry"]["total-span"]
    centre = parts["tail-assembly/fin/fin-loft"].control_points.reshape(-1, 3).mean(0) - span * np.array(
        [0, 0.03, 0.055]
    )
    pictures = []
    for tail, records in SHOWN.read("tails.json").items():
        model = pieces({**body, **surfaces(records)}, span)
        study = next(
            row for row in json.loads((RESULTS / "tail-types.json").read_text())[SHOWN.folder] if row["tail"] == tail
        )
        horizontal, vertical = study["horizontal_area"], study["vertical_area"]
        detail = f"{horizontal:.0f} m² + {vertical:.0f} m² = {horizontal + vertical:.0f} m²"
        picture = render(model, (0.95, 1.15, 0.6), centre=centre, height=0.46 * span)
        pictures.append((picture, tail, detail if vertical else f"{horizontal:.0f} m²"))
    gallery(
        pictures,
        "six-tails",
        "One input decides the tail, and the application sizes it again",
        "The Boeing 747 model with each of the six tail types. Area of the horizontal tail (green) + area of the fins (orange).",
    )


def lift_curves() -> None:
    """The polars of the same airfoil at different thicknesses, and the maximum lift against the thickness."""
    sections = {
        key: sorted(
            (a.read("sections.json")[key] for a in AIRCRAFT if key in a.read("sections.json")),
            key=lambda section: section["thickness"],
        )
        for key in ("wing", "tail", "fin")
    }
    titles = {"wing": "Wing", "tail": "Horizontal tail or V-tail", "fin": "Fin"}
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.6), gridspec_kw={"height_ratios": [3.6, 1]})
    fig.subplots_adjust(left=0.045, right=0.985, top=0.80, bottom=0.02, wspace=0.16, hspace=0.24)
    for column, (key, title) in enumerate(titles.items()):
        ax, below = axes[0, column], axes[1, column]
        shades = LinearSegmentedColormap.from_list(key, [PARTS[key] + "55", PARTS[key], INK])
        for i, section in enumerate(sections[key]):
            colour = shades(0.75 * i / (len(sections[key]) - 1))
            polar, outline = np.array(section["polar"]), np.array(section["section"])
            ax.plot(polar[:, 0], polar[:, 1], color=colour, lw=1.8)
            ax.plot(section["stall_angle"], section["cl_max"], "o", color=colour, ms=6, mec="white", mew=1, zorder=5)
            below.plot(outline[:, 0], outline[:, 1], color=colour, lw=1.3)
            axes[0, 3].plot(100 * section["thickness"], section["cl_max"], "o", color=PARTS[key], ms=8, mec="white")
        thin, thick = sections[key][0], sections[key][-1]
        x, y = {"wing": (13.2, 0.96), "tail": (14.2, 1.58), "fin": (12.0, 0.84)}[key]
        ax.text(x, y, f"{100 * thin['thickness']:.0f} % thick", fontsize=8.5, color=INK)
        ax.annotate(
            f"{100 * thick['thickness']:.0f} % thick",
            (thick["stall_angle"], thick["cl_max"]),
            xytext=(8, 4),
            textcoords="offset points",
            fontsize=8.5,
            color=INK,
        )
        ax.set_title(title, loc="left", fontsize=10.5, color=INK)
        ax.set_xlim(-1, 31)
        ax.set_ylim(-0.1, 2.6)
        ax.set_xticks([0, 10, 20, 30])
        ax.set_xlabel("angle of attack [°]")
        ax.tick_params(length=0, labelleft=column == 0)
        ax.axhline(0, color=AXIS, lw=0.8)
        below.set_aspect("equal")
        below.set_axis_off()
        below.set_xlim(-0.05, 1.05)
    last = axes[0, 3]
    for key, place in (("wing", (10.3, 1.83)), ("tail", (11.5, 2.29)), ("fin", (17.4, 1.80))):
        points = np.array([(100 * s["thickness"], s["cl_max"]) for s in sections[key]])
        last.plot(points[:, 0], points[:, 1], color=PARTS[key], lw=1.4, zorder=1)
        last.text(*place, key, color=INK, fontsize=9)
    last.set_title("Maximum lift", loc="left", fontsize=10.5, color=INK)
    last.set_xlabel("thickness [% of the chord]")
    last.set_ylim(-0.1, 2.6)
    last.set_xlim(4, 21.5)
    last.tick_params(length=0, labelleft=False)
    axes[1, 3].set_axis_off()
    for ax in axes[0]:
        ax.grid(color=GRID, lw=0.8)
    axes[0, 0].set_ylabel("lift coefficient of the section")
    heading(
        fig,
        "Thin sections stall early: the maximum lift grows with the thickness, up to about 11 %",
        "Sections at 75 % of the span of the six aircraft, analysed with XFOIL. Dots: the maximum that the application reports.\n"
        "The wings of all aircraft have the same airfoil at different thicknesses, and so have the tails and the fins (outlines below).",
    )
    save(fig, "lift-curves")


def tail_types() -> None:
    """What each tail type does to area, weight and centre-of-gravity limit, and which wakes it meets."""
    study = json.loads((RESULTS / "tail-types.json").read_text())
    columns = (
        ("Tail area", "against the conventional\ntail [%]", (-19, 10)),
        ("Tail weight", "against the conventional\ntail [%]", (-19, 17)),
        ("Most aft centre of gravity", "against the conventional\ntail [% of the MAC]", (-4, 25)),
        ("Tail in the wake of the wing", "0: lower boundary,\n1: upper boundary", (-0.62, 1.12)),
        ("Rudder in clean air", "outside the wake of the tail\nin a spin [%]", (-9, 109)),
    )
    values = np.full((len(AIRCRAFT), len(TAIL_TYPES), len(columns)), np.nan)
    for i, aircraft in enumerate(AIRCRAFT):
        first = study[aircraft.folder][0]
        for j, row in enumerate(study[aircraft.folder]):
            for k, quantity in enumerate(("area", "weight_kg")):
                own, base = (r[f"horizontal_{quantity}"] + r[f"vertical_{quantity}"] for r in (row, first))
                values[i, j, k] = 100 * (own / base - 1)
            values[i, j, 2] = 100 * (row["aft_cg_limit"] - first["aft_cg_limit"])
            values[i, j, 3] = row["position_in_wake"]
            if row["rudder_in_clean_air"] is not None:
                values[i, j, 4] = 100 * row["rudder_in_clean_air"]
    # With three engines and a V-, C- or H-tail the application moves the engines and takes other coefficients,
    # so the DC-10 is not compared with itself there.
    values[[a.folder for a in AIRCRAFT].index("douglas_dc_10_30"), 3:] = np.nan

    fig, axes = plt.subplots(1, len(columns), figsize=(12, 4.7), sharey=True)
    fig.subplots_adjust(left=0.098, right=0.99, top=0.72, bottom=0.165, wspace=0.09)
    rows = np.arange(len(TAIL_TYPES))
    for k, (ax, (title, unit, limits)) in enumerate(zip(axes, columns, strict=True)):
        if k < 3:
            ax.axvline(0, color=AXIS, lw=1)
        else:
            first, last, label = ((0, 1, "in the wake"), (100 / 3, 100, "at least a third"))[k - 3]
            ax.axvspan(first, last, color="#f3f3f3", lw=0)
            ax.text((first + last) / 2, -0.62, label, ha="center", va="center", fontsize=8.5, color=MUTED)
            ax.set_xticks(([0, 0.5, 1], [0, 50, 100])[k - 3])
        for j in rows:
            column = values[:, j, k][~np.isnan(values[:, j, k])]
            if not len(column):
                ax.text(
                    50,
                    j,
                    "fins at the tips" if j > 3 else "no fin",
                    ha="center",
                    va="center",
                    color=MUTED,
                    fontsize=8.5,
                )
                continue
            ax.plot([column.min(), column.max()], [j, j], color="#c9ddf6", lw=6, solid_capstyle="round", zorder=2)
            ax.scatter(column, np.full(len(column), j), s=36, color=BLUE, ec="white", lw=1, zorder=3)
        ax.set_yticks(rows, TAIL_TYPES)
        ax.set_ylim(len(TAIL_TYPES) - 0.5, -0.9)
        ax.set_xlim(limits)
        ax.set_xlabel(unit, fontsize=9)
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.tick_params(length=0)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", labelcolor=INK)
    heading(
        fig,
        "No tail wins everywhere: what a T-tail saves in area it pays for with the risk of a deep stall",
        "Each dot is one aircraft, sized again with this tail type and the same tail volume coefficients. The DC-10 has no dots\n"
        "for the V-, C- and H-tail: with three engines, the application moves the engines to the fuselage for them.",
    )
    save(fig, "tail-types")


def stall_wake() -> None:
    """The aircraft from the side with a low tail and with a T-tail, and the wake at the span of the tail."""
    parts = read_surfaces(SHOWN.results / "surfaces.json")
    body = {name: s for name, s in parts.items() if not name.startswith("tail-assembly")}
    sizing, tails = SHOWN.read("sizing.json"), SHOWN.read("tails.json")
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.5))
    fig.subplots_adjust(left=0.012, right=0.988, top=0.70, bottom=0.0, wspace=0.03)
    first, end = -36.0, 54.5  # both drawings at the same scale
    for ax, tail, verdict in zip(axes, TAIL_TYPES[:2], ("below the wake", "in the wake"), strict=True):
        drawn = {**body, **surfaces(tails[tail])}
        model = pieces(drawn, sizing["geometry"]["total-span"])
        paint(ax, model, np.array([0, 1.0, 0]), np.array([0, 0, 1.0]))
        profile = mean_profile(panel(drawn["tail-assembly/wings 0/tail-loft"]))
        stalled = wake(sizing, abs(profile.leading_edge[0]))
        (_, top), (low, _) = stalled.limits(end), stalled.limits(end)
        corners = [stalled.leading_edge[1:], (end, top), (end, low), stalled.trailing_edge[1:]]
        ax.add_patch(plt.Polygon(corners, facecolor="#f4b942", alpha=0.28, lw=0, zorder=5))
        for start, height in ((stalled.leading_edge, top), (stalled.trailing_edge, low)):
            ax.plot([start[1], end], [start[2], height], color="#b97a00", lw=1.1, zorder=6)
        chord = np.array([profile.leading_edge, profile.trailing_edge])
        ax.plot(chord[:, 1], chord[:, 2], color=INK, lw=2.6, solid_capstyle="round", zorder=7)
        ax.set_title(f"{tail}: {verdict}", loc="left", fontsize=10.5, color=INK, fontweight="bold")
        ax.set_aspect("equal")
        ax.set_xlim(first, end)
        ax.set_ylim(-6, 21)
        ax.set_axis_off()
    heading(
        fig,
        "Deep stall: would the tail still work when the wing has stalled?",
        "The Boeing 747 model with two tails. Yellow: the wake of the stalled wing at the span of the tail's mean chord (black line).\n"
        "Its boundaries rise by 1 : 2.5 from the leading edge and by 1 : 5 from the trailing edge.",
    )
    save(fig, "stall-wake")


def three_view() -> None:
    """The drawing the application writes, cut to its content."""
    with pymupdf.open(SHOWN.results / "three-view.pdf") as document:
        page = document[0]
        area = page.rect.width * page.rect.height
        boxes = [d["rect"] for d in page.get_drawings() if d["rect"].width * d["rect"].height < area / 2]
        box = pymupdf.Rect(boxes[0])
        for other in boxes[1:]:
            box |= other
        drawing = page.get_pixmap(dpi=200, clip=box + (-12, -12, 12, 12))  # noqa: RUF005 (it enlarges the rectangle)
    save(Image.frombytes("RGB", (drawing.width, drawing.height), drawing.samples), "three-view")


def six_aircraft() -> None:
    gallery(
        [(render(pieces_of(a), (0.6, -1.3, 0.9)), a.name, a.description) for a in AIRCRAFT],
        "six-aircraft",
        "Six input files, six aircraft",
        "Models drawn by the application, each from an input file of 38 numbers.",
    )


FIGURES = {
    "six-aircraft": six_aircraft,
    "top-views": top_views,
    "six-tails": six_tails,
    "lift-curves": lift_curves,
    "tail-types": tail_types,
    "stall-wake": stall_wake,
    "three-view": three_view,
}


def draw(name: str) -> None:
    FIGURES[name]()


def main() -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        list(pool.map(draw, sys.argv[1:] or FIGURES))


if __name__ == "__main__":
    main()
