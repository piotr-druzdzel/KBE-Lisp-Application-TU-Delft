"""IGES and STL files from the B-spline surfaces, with the Open CASCADE kernel.

Commercial GDL writes the IGES file itself (slot Generate-IGES-model). Open-source Gendl has no IGES
translator, so its surfaces become files here, with the control points as they are.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import numpy as np
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.collections import Array1_double, Array1_int, Array2_double, Array2_gp_Pnt
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.IGESControl import IGESControl_Reader, IGESControl_Writer
from OCP.StlAPI import StlAPI_Writer
from OCP.TCollection import TCollection_HAsciiString
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Face, TopoDS_Shape

from geometry import Surface

Mesh = tuple[np.ndarray, np.ndarray]  # points, and triangles as rows of three point numbers
MILLIMETRES = 1000.0  # in a metre; Open CASCADE takes the lengths of a shape as millimetres


def face(surface: Surface, scale: float = 1.0) -> TopoDS_Face:
    """GDL lists the control points row by row along v, Open CASCADE wants them by u and v."""
    rows, columns = surface.weights.shape
    poles, weights = Array2_gp_Pnt(1, columns, 1, rows), Array2_double(1, columns, 1, rows)
    for v in range(rows):
        for u in range(columns):
            poles.SetValue(u + 1, v + 1, gp_Pnt(*(scale * surface.control_points[v, u]).tolist()))
            weights.SetValue(u + 1, v + 1, float(surface.weights[v, u]))

    def knots(vector: np.ndarray) -> tuple[Array1_double, Array1_int]:
        values, counts = np.unique(vector, return_counts=True)
        knot_values, multiplicities = Array1_double(1, len(values)), Array1_int(1, len(values))
        for i, (value, count) in enumerate(zip(values, counts, strict=True), start=1):
            knot_values.SetValue(i, float(value))
            multiplicities.SetValue(i, int(count))
        return knot_values, multiplicities

    (u_knots, u_counts), (v_knots, v_counts) = knots(surface.u_knots), knots(surface.v_knots)
    geometry = Geom_BSplineSurface(
        poles, weights, u_knots, v_knots, u_counts, v_counts, surface.u_degree, surface.v_degree
    )
    return BRepBuilderAPI_MakeFace(geometry, 1e-6 * scale).Face()


def model(surfaces: Iterable[Surface], scale: float = 1.0) -> TopoDS_Compound:
    """One shape with a face for each surface, in the same order."""
    builder, compound = BRep_Builder(), TopoDS_Compound()
    builder.MakeCompound(compound)
    for surface in surfaces:
        builder.Add(compound, face(surface, scale))
    return compound


def write_iges(surfaces: Iterable[Surface], path: Path) -> None:
    """A file in metres, the unit of the application."""
    writer = IGESControl_Writer("M", 0)
    header = writer.Model().GlobalSection()
    header.SetAuthorName(TCollection_HAsciiString("KBE application"))
    header.SetFileName(TCollection_HAsciiString(path.name))
    for set_date in (header.SetDate, header.SetLastChangeDate):  # a fixed one, so that equal surfaces give equal files
        set_date(TCollection_HAsciiString("20160101.000000"))
    writer.Model().SetGlobalSection(header)
    if not writer.AddShape(model(surfaces, MILLIMETRES)):
        raise ValueError(f"no geometry for {path}")
    writer.ComputeModel()
    if not writer.Write(str(path)):
        raise OSError(f"cannot write {path}")


def read_iges(path: Path) -> TopoDS_Shape:
    """The shape in millimetres."""
    reader = IGESControl_Reader()
    reader.ReadFile(str(path))
    reader.TransferRoots()
    return reader.OneShape()


def mesh(shape: TopoDS_Shape, tolerance: float, angle: float = 0.35) -> None:
    """Triangulates the faces in place; the tolerance is in the unit of the shape, the angle in radians."""
    BRepMesh_IncrementalMesh(shape, tolerance, False, angle, True)


def write_stl(shape: TopoDS_Shape, path: Path) -> None:
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    writer.Write(shape, str(path))


def triangles(shape: TopoDS_Shape) -> list[Mesh]:
    """The triangles of every face of a meshed shape, in the order of the faces."""
    meshes = []
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    while explorer.More():
        current = TopoDS.Face(explorer.Current())
        location = TopLoc_Location()
        triangulation = BRep_Tool.Triangulation_s(current, location)
        transform = location.Transformation()
        nodes = [triangulation.Node(i).Transformed(transform) for i in range(1, triangulation.NbNodes() + 1)]
        corners = [triangulation.Triangle(i) for i in range(1, triangulation.NbTriangles() + 1)]
        points = np.array([[p.X(), p.Y(), p.Z()] for p in nodes])
        numbers = np.array([[t.Value(1), t.Value(2), t.Value(3)] for t in corners]) - 1
        if current.Orientation() == TopAbs_REVERSED:
            numbers = numbers[:, ::-1]
        meshes.append((points, numbers))
        explorer.Next()
    return meshes
