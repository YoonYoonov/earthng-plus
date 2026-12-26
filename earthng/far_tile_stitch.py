"""Offline mixed-LOD boundary stitching for EGFT far tiles.

The coarser tile adopts every finer-neighbour boundary sample along shared edge
intervals. Its incident surface triangles are split at those samples and skirts
are rebuilt from the expanded perimeter. No runtime or EGFT schema change is needed.
"""
from __future__ import annotations

import math
import numpy as np


_EPS = 1e-6


def _edge(bounds, other):
    """Return (axis, coordinate, lo, hi, own_side) for a shared edge, else None."""
    x0, y0, x1, y1 = map(float, bounds)
    a0, b0, a1, b1 = map(float, other)
    for axis, c, oc, lo, hi, olo, ohi, side in (
        ("v", x0, a1, y0, y1, b0, b1, "minx"),
        ("v", x1, a0, y0, y1, b0, b1, "maxx"),
        ("h", y0, b1, x0, x1, a0, a1, "miny"),
        ("h", y1, b0, x0, x1, a0, a1, "maxy"),
    ):
        overlap_lo, overlap_hi = max(lo, olo), min(hi, ohi)
        if abs(c - oc) <= _EPS and overlap_hi - overlap_lo > _EPS:
            return axis, (c + oc) * 0.5, overlap_lo, overlap_hi, side
    return None


def _boundary_samples(neighbour, edge):
    axis, coordinate, lo, hi, side = edge
    bounds = neighbour["bounds"]
    surface = np.asarray(neighbour["mesh"]["surface"], dtype=np.float64)
    n = surface.shape[0]
    if axis == "v":
        col = 0 if abs(bounds[0] - coordinate) <= _EPS else n - 1
        values = surface[:, col]
        start, step = bounds[1], (bounds[3] - bounds[1]) / (n - 1)
    else:
        row = 0 if abs(bounds[1] - coordinate) <= _EPS else n - 1
        values = surface[row, :]
        start, step = bounds[0], (bounds[2] - bounds[0]) / (n - 1)
    coords = start + np.arange(n) * step
    mask = (coords >= lo - _EPS) & (coords <= hi + _EPS)
    # surface is already in absolute DEM elevation units; z_origin is only the
    # local vertex-buffer offset used by positions.
    return [(float(c), float(z)) for c, z in zip(coords[mask], values[mask])]


def _edge_vertices(positions, bounds, side):
    x0, y0, x1, y1 = map(float, bounds)
    p = np.asarray(positions)
    if side == "minx":
        ids = np.where(np.abs(p[:, 0] - x0) <= _EPS)[0]
        return sorted(ids, key=lambda i: p[i, 1])
    if side == "maxx":
        ids = np.where(np.abs(p[:, 0] - x1) <= _EPS)[0]
        return sorted(ids, key=lambda i: p[i, 1])
    if side == "miny":
        ids = np.where(np.abs(p[:, 1] - y0) <= _EPS)[0]
        return sorted(ids, key=lambda i: p[i, 0])
    ids = np.where(np.abs(p[:, 1] - y1) <= _EPS)[0]
    return sorted(ids, key=lambda i: p[i, 0])


def _split_face(face, u, v, chain):
    """Split one oriented triangle edge into a winding-preserving fan."""
    a, b, c = map(int, face)
    if (a, b) == (u, v):
        return [[chain[i], chain[i + 1], c] for i in range(len(chain) - 1)]
    if (b, c) == (u, v):
        return [[a, chain[i], chain[i + 1]] for i in range(len(chain) - 1)]
    if (c, a) == (u, v):
        return [[chain[i + 1], b, chain[i]] for i in range(len(chain) - 1)]
    if (a, b) == (v, u):
        rev = list(reversed(chain))
        return [[rev[i], rev[i + 1], c] for i in range(len(rev) - 1)]
    if (b, c) == (v, u):
        rev = list(reversed(chain))
        return [[a, rev[i], rev[i + 1]] for i in range(len(rev) - 1)]
    if (c, a) == (v, u):
        rev = list(reversed(chain))
        return [[rev[i + 1], b, rev[i]] for i in range(len(rev) - 1)]
    return None


def stitch_tile(item, neighbours):
    """Constrain this (coarser) tile to finer neighbours; mutate and return item.

    Neighbours must be seam records containing level, bounds and mesh.surface/z_origin.
    The input tile's mesh arrays are the same layout emitted by far_local_mesh.
    """
    level = int(item["level"])
    mesh = item["mesh"]
    bounds = item["bounds"]
    positions = np.asarray(mesh["positions"], dtype=np.float64).tolist()
    normals = np.asarray(mesh["normals"], dtype=np.float64).tolist()
    palette = np.asarray(mesh["palette_uv"], dtype=np.float64).tolist()
    planar = np.asarray(mesh["planar_uv"], dtype=np.float64).tolist()
    triangles = np.asarray(mesh["triangles"], dtype=np.uint32).tolist()
    z_origin = float(mesh["z_origin"])
    surface_grid = np.asarray(mesh["surface"])
    top_vertex_limit = len(positions) - 4 * surface_grid.shape[0]
    if top_vertex_limit <= 0:
        raise ValueError("mixed-LOD stitch could not identify the original surface vertices")
    constraints = {}

    for neighbour in neighbours:
        if int(neighbour["level"]) >= level:
            continue
        shared = _edge(bounds, neighbour["bounds"])
        if shared is None:
            continue
        axis, coordinate, lo, hi, side = shared
        along_origin = float(bounds[1] if axis == "v" else bounds[0])
        for along, world_z in _boundary_samples(neighbour, shared):
            local_along = along - along_origin
            key = (axis, round(coordinate, 6), round(local_along, 6))
            previous = constraints.get(key)
            if previous is not None and abs(previous[3] - world_z) > 1e-4:
                raise ValueError("finer neighbours disagree on a shared canonical edge elevation")
            constraints[key] = (axis, coordinate, local_along, world_z, side)

    if not constraints:
        return item

    # Mesh XY coordinates are tile-local, while manifest bounds are projected-world.
    local_bounds = [0.0, 0.0, float(bounds[2]) - float(bounds[0]),
                    float(bounds[3]) - float(bounds[1])]
    # Process each constrained edge as one ordered chain. Existing coarse boundary
    # vertices are retained; fine-only samples are inserted with interpolated attributes.
    # Two fine neighbours can meet at a coarse tile corner while constraining
    # different edge groups. Check that shared corner before either group snaps
    # the same coarse vertex; otherwise iteration order could choose one height.
    x0, y0, x1, y1 = map(float, bounds)
    corner_heights = {}
    for axis, coordinate, along, world_z, side in constraints.values():
        world_x, world_y = ((coordinate, y0 + along) if axis == "v"
                            else (x0 + along, coordinate))
        at_corner = ((abs(world_x - x0) <= _EPS or abs(world_x - x1) <= _EPS)
                     and (abs(world_y - y0) <= _EPS or abs(world_y - y1) <= _EPS))
        if at_corner:
            corner = (round(world_x, 6), round(world_y, 6))
            previous = corner_heights.get(corner)
            if previous is not None and abs(previous - world_z) > 1e-4:
                raise ValueError("finer neighbours disagree on a shared corner elevation")
            corner_heights[corner] = world_z

    groups = {}
    for value in constraints.values():
        groups.setdefault((value[0], value[1], value[4]), []).append(value)

    for (axis, coordinate, side), values in groups.items():
        vertices = [i for i in _edge_vertices(positions, local_bounds, side)
                    if i < top_vertex_limit]
        along_axis = 1 if axis == "v" else 0
        vertices.sort(key=lambda i: positions[i][along_axis])
        samples = sorted(values, key=lambda v: v[2])
        # A fine neighbour may cover only part of the coarse edge. Keep the
        # coarse vertices bracketing that interval, even when they lie outside
        # the overlap, so a fine sample between two coarse knots can be inserted.
        lo, hi = samples[0][2], samples[-1][2]
        start = max((index for index, vertex in enumerate(vertices)
                     if positions[vertex][along_axis] <= lo + _EPS), default=0)
        end = next((index for index, vertex in enumerate(vertices)
                    if positions[vertex][along_axis] >= hi - _EPS), len(vertices) - 1)
        vertices = vertices[start:end + 1]
        if len(vertices) < 2:
            raise ValueError("mixed-LOD stitch could not find a coarse boundary segment")
        for u, v in zip(vertices, vertices[1:]):
            au, av = positions[u][along_axis], positions[v][along_axis]
            # Snap existing coarse lattice vertices to the canonical fine-edge
            # elevations as well as inserting fine-only coordinates.
            for vertex, along in ((u, au), (v, av)):
                match = next((s for s in samples if abs(s[2] - along) <= _EPS), None)
                if match is not None:
                    positions[vertex][2] = match[3] - z_origin
            inserts = [s for s in samples if au + _EPS < s[2] < av - _EPS]
            if not inserts:
                continue
            chain = [u]
            for sample in inserts:
                t = (sample[2] - au) / (av - au)
                point = [positions[u][k] * (1 - t) + positions[v][k] * t for k in range(3)]
                point[along_axis] = sample[2]
                point[2] = sample[3] - z_origin
                normal = np.asarray(normals[u]) * (1 - t) + np.asarray(normals[v]) * t
                length = float(np.linalg.norm(normal))
                if not math.isfinite(length) or length <= 1e-12:
                    raise ValueError("mixed-LOD stitch produced an invalid interpolated normal")
                normal = (normal / length).tolist()
                pu = [palette[u][k] * (1 - t) + palette[v][k] * t for k in range(2)]
                pl = [planar[u][k] * (1 - t) + planar[v][k] * t for k in range(2)]
                new_id = len(positions)
                positions.append(point)
                normals.append(normal)
                palette.append(pu)
                planar.append(pl)
                chain.append(new_id)
            chain.append(v)

            replaced = False
            new_faces = []
            for face in triangles:
                split = _split_face(face, u, v, chain)
                if split is None:
                    new_faces.append(face)
                else:
                    new_faces.extend(split)
                    replaced = True
            if not replaced:
                raise ValueError("mixed-LOD stitch found no surface triangle on constrained edge")
            triangles = new_faces

    # Verify the stitched top boundary against every canonical finer sample.
    # This checks actual geometry vertices rather than interpolating a coarse DEM grid.
    for axis, coordinate, along, world_z, side in constraints.values():
        boundary_axis = 0 if axis == "v" else 1
        along_axis = 1 if axis == "v" else 0
        local_boundary = coordinate - (x0 if axis == "v" else y0)
        candidates = [p for p in positions
                      if abs(p[boundary_axis] - local_boundary) <= _EPS
                      and abs(p[along_axis] - along) <= _EPS]
        if not candidates:
            raise ValueError("mixed-LOD stitch omitted a canonical boundary sample")
        observed = max(float(p[2]) for p in candidates) + z_origin
        if abs(observed - world_z) > 1e-4:
            raise ValueError("mixed-LOD stitched boundary does not match canonical fine elevation")

    # Remove old skirts, identified by triangles that reference vertices below the
    # original surface at a duplicated XY. Keep all surface topology, then regenerate
    # skirts from the complete boundary lattice including newly inserted vertices.
    xy_to_top = {}
    for i, p in enumerate(positions):
        xy_to_top.setdefault((round(p[0], 6), round(p[1], 6)), []).append(i)
    bottom_ids = set()
    for ids in xy_to_top.values():
        if len(ids) > 1:
            ordered = sorted(ids, key=lambda i: positions[i][2])
            for i in ordered[:-1]:
                bottom_ids.add(i)
    surface_faces = [f for f in triangles if not any(int(i) in bottom_ids for i in f)]
    if not surface_faces:
        raise ValueError("mixed-LOD stitch removed all surface triangles")
    triangles = surface_faces

    x0, y0, x1, y1 = map(float, bounds)
    perimeter = []
    for side in ("miny", "maxx", "maxy", "minx"):
        ids = [i for i in _edge_vertices(positions, local_bounds, side) if i not in bottom_ids]
        if side == "maxy" or side == "minx":
            ids.reverse()
        # A corner can be shared by consecutive runs, as in the native builder.
        perimeter.append(ids)

    skirt_depth = float(mesh["skirt_depth"])
    for run in perimeter:
        previous = None
        for top in run:
            low = len(positions)
            p = positions[top]
            positions.append([p[0], p[1], p[2] - skirt_depth])
            normals.append(normals[top][:])
            palette.append(palette[top][:])
            planar.append(planar[top][:])
            if previous is not None:
                last_top, last_low = previous
                triangles.append([last_top, last_low, top])
                triangles.append([top, last_low, low])
            previous = (top, low)

    # Drop the obsolete skirt vertices and any unused RTIN vertices so the stitched
    # tile does not pay twice for its old and regenerated perimeter buffers.
    used = sorted({int(index) for face in triangles for index in face})
    remap = {old: new for new, old in enumerate(used)}
    positions = [positions[i] for i in used]
    normals = [normals[i] for i in used]
    palette = [palette[i] for i in used]
    planar = [planar[i] for i in used]
    triangles = [[remap[int(i)] for i in face] for face in triangles]

    mesh["positions"] = np.asarray(positions, dtype=np.float64)
    mesh["normals"] = np.asarray(normals, dtype=np.float64)
    mesh["palette_uv"] = np.asarray(palette, dtype=np.float64)
    mesh["planar_uv"] = np.asarray(planar, dtype=np.float64)
    mesh["triangles"] = np.asarray(triangles, dtype=np.uint32)
    return item
