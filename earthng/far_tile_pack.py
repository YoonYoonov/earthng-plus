"""Versioned, deterministic local far-tile serialization for NextGen Terrain.

This is an offline-pack primitive. It deliberately does not alter the legacy EGF1 far
raster path or the active Lua renderer; callers must opt in after producing compatible
quadtree tiles and shipping a matching runtime reader.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import zipfile

import numpy as np


SCHEMA = "earthng-far-quadtree-v1"
MAGIC = b"EGFT"
FORMAT_VERSION = 1
HEADER = struct.Struct("<4sHHiiiii")
ARRAY_ORDER = ("positions", "normals", "palette_uv", "planar_uv", "triangles")
TILE_ROOT = "earthng/far/v1/tiles"
MANIFEST_PATH = "earthng/far/v1/manifest.json"
_KEY = re.compile(r"[a-z0-9][a-z0-9_-]{0,95}\Z")


def _finite_scalar(value, label, *, positive=False, nonnegative=False):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    if positive and value <= 0:
        raise ValueError(f"{label} must be positive")
    if nonnegative and value < 0:
        raise ValueError(f"{label} must be non-negative")
    return value


def _namespace_parts(namespace):
    if namespace is None:
        return None
    if isinstance(namespace, (tuple, list)) and len(namespace) == 2:
        country, region = namespace
        if not all(isinstance(v, str) and _KEY.fullmatch(v) for v in (country, region)):
            raise ValueError("country/region far namespace must contain lowercase identifiers")
        return country, region
    if isinstance(namespace, str) and _KEY.fullmatch(namespace):
        return namespace
    raise ValueError("far tile namespace must be a short lowercase identifier or (country, region)")


def _namespace_root(namespace=None):
    parts = _namespace_parts(namespace)
    if parts is None:
        return TILE_ROOT
    if isinstance(parts, tuple):
        country, region = parts
        return f"earthng/countries/{country}/far/v1/regions/{region}/tiles"
    return f"earthng/far/v1/regions/{parts}/tiles"


def manifest_path(namespace=None):
    parts = _namespace_parts(namespace)
    if parts is None:
        return MANIFEST_PATH
    if isinstance(parts, tuple):
        country, region = parts
        return f"earthng/countries/{country}/far/v1/regions/{region}/manifest.json"
    return f"earthng/far/v1/regions/{parts}/manifest.json"


def tile_path(level, x, y, namespace=None):
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (level, x, y)):
        raise ValueError("tile level and coordinates must be integers")
    if level < -2 or level > 10:
        raise ValueError("tile level must be in [-2, 10]")
    return f"{_namespace_root(namespace)}/{level}/{x}/{y}.egft"


def encode_tile(level, x, y, mesh, namespace=None):
    """Encode the output of Kernels.far_local_mesh as a bounded little-endian tile."""
    path = tile_path(level, x, y, namespace)
    arrays = {}
    expected = {"positions": 3, "normals": 3, "palette_uv": 2, "planar_uv": 2, "triangles": 3}
    for name, width in expected.items():
        raw = np.asarray(mesh[name])
        if raw.ndim != 2 or raw.shape[1] != width:
            raise ValueError(f"{name} must be an Nx{width} array")
        if name == "triangles":
            # Validate before uint32 conversion: NumPy wraps negative signed values
            # to huge positive indices, making a post-cast negative check useless.
            if raw.dtype.kind not in "iuf" or not np.isfinite(raw).all():
                raise ValueError("triangle indices must be finite non-negative integers")
            if np.any(raw < 0) or np.any(raw > np.iinfo(np.uint32).max):
                raise ValueError("triangle indices must be finite non-negative integers in uint32 range")
            if raw.dtype.kind == "f" and np.any(raw != np.floor(raw)):
                raise ValueError("triangle indices must be finite non-negative integers")
            arr = np.ascontiguousarray(raw.astype(np.uint32))
        else:
            arr = np.ascontiguousarray(raw.astype(np.float32))
            if not np.isfinite(arr).all():
                raise ValueError(f"{name} contains non-finite values")
        arrays[name] = arr
    vertex_count = len(arrays["positions"])
    triangle_count = len(arrays["triangles"])
    if not 1 <= vertex_count <= 1_000_000 or not 1 <= triangle_count <= 2_000_000:
        raise ValueError("far tile geometry exceeds supported vertex/triangle limits")
    if any(len(arrays[name]) != vertex_count for name in ("normals", "palette_uv", "planar_uv")):
        raise ValueError("all per-vertex arrays must have the same length")
    if int(arrays["triangles"].max()) >= vertex_count:
        raise ValueError("triangle index references a missing vertex")
    if int(arrays["triangles"].min()) < 0:
        raise ValueError("triangle indices cannot be negative")
    header = HEADER.pack(MAGIC, FORMAT_VERSION, 0, level, x, y, vertex_count, triangle_count)
    return path, header + b"".join(arrays[name].tobytes(order="C") for name in ARRAY_ORDER)


def _tile_record(level, x, y, bounds, size, spacing, max_error, mesh, path, payload):
    if len(bounds) != 4:
        raise ValueError("tile bounds must be [min_x, min_y, max_x, max_y]")
    bounds = [_finite_scalar(v, "tile bound") for v in bounds]
    if bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
        raise ValueError("tile bounds must have positive width and height")
    size = _finite_scalar(size, "tile size", positive=True)
    spacing = _finite_scalar(spacing, "sample spacing", positive=True)
    max_error = _finite_scalar(max_error, "maximum error", nonnegative=True)
    return {
        "level": level, "x": x, "y": y, "path": path,
        "bounds": bounds, "size": size, "spacing": spacing,
        "maxError": max_error,
        "zOrigin": _finite_scalar(mesh["z_origin"], "mesh z origin"),
        "coordinateUnits": "metres",
        "vertexCount": int(len(mesh["positions"])),
        "triangleCount": int(len(mesh["triangles"])),
        "verticalError": _finite_scalar(mesh["vertical_error"], "vertical error", nonnegative=True),
        "normalError": _finite_scalar(mesh["normal_error"], "normal error", nonnegative=True),
        "skirtDepth": _finite_scalar(mesh["skirt_depth"], "skirt depth", nonnegative=True),
        "sink": None if mesh.get("sink") is None else _finite_scalar(mesh["sink"], "terrain sink"),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "bytes": len(payload),
    }


def append_tiles(archive, tiles, *, generator="earthng-nextgen", namespace=None, record=None):
    """Append unique tile payloads and one deterministic manifest to an open ZipFile.

    Each item is a mapping with level/x/y/bounds/size/spacing/max_error/mesh.
    The ZIP is intentionally not committed/closed here so the country builder controls
    atomic replacement of the complete pack.
    """
    if not isinstance(archive, zipfile.ZipFile) or archive.mode not in ("a", "w"):
        raise ValueError("archive must be an open writable ZipFile")
    if not isinstance(generator, str) or not _KEY.fullmatch(generator):
        raise ValueError("generator must be a short lowercase identifier")
    if record is not None and not callable(getattr(record, "append", None)):
        raise ValueError("record must provide append(member)")
    manifest_member = manifest_path(namespace)
    existing = set(archive.namelist())
    if manifest_member in existing:
        raise ValueError("far quadtree manifest already exists in archive")
    records, seen = [], set()
    for item in tiles:
        level, x, y = item["level"], item["x"], item["y"]
        path, payload = encode_tile(level, x, y, item["mesh"], namespace)
        if path in existing or path in seen:
            raise ValueError(f"duplicate far tile path: {path}")
        seen.add(path)
        records.append(_tile_record(level, x, y, item["bounds"], item["size"],
                                    item["spacing"], item["max_error"], item["mesh"], path, payload))
        info = zipfile.ZipInfo(path, date_time=(2020, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.compress_level = 9
        info.external_attr = 0o600 << 16
        archive.writestr(info, payload)
        if record is not None:
            record.append(("deflated", path, payload))
    if not records:
        raise ValueError("cannot write an empty far quadtree pack")
    records.sort(key=lambda r: (r["level"], r["y"], r["x"]))
    levels = sorted({item["level"] for item in records})
    manifest = {
        "schema": SCHEMA, "formatVersion": FORMAT_VERSION, "generator": generator,
        "tileCount": len(records), "levels": levels,
        "minLevel": levels[0], "maxLevel": levels[-1], "tiles": records,
    }
    encoded = (json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    info = zipfile.ZipInfo(manifest_member, date_time=(2020, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o600 << 16
    archive.writestr(info, encoded)
    if record is not None:
        record.append(("deflated", manifest_member, encoded))
    return manifest


def validate_archive(archive, namespace=None):
    """Verify schema, unique paths, tile hashes, headers and geometry counts."""
    try:
        manifest = json.loads(archive.read(manifest_path(namespace)))
    except (KeyError, ValueError, UnicodeDecodeError) as exc:
        raise ValueError("missing or invalid NextGen far manifest") from exc
    if manifest.get("schema") != SCHEMA or manifest.get("formatVersion") != FORMAT_VERSION:
        raise ValueError("unsupported NextGen far tile schema")
    tiles = manifest.get("tiles")
    if not isinstance(tiles, list) or not tiles or manifest.get("tileCount") != len(tiles):
        raise ValueError("far manifest tile count is invalid")
    seen = set()
    observed_levels = set()
    for record in tiles:
        observed_levels.add(record.get("level"))
        path = record.get("path")
        if not isinstance(path, str) or path in seen or path != tile_path(record["level"], record["x"], record["y"], namespace):
            raise ValueError("far manifest contains an invalid or duplicate tile path")
        seen.add(path)
        try:
            payload = archive.read(path)
        except KeyError as exc:
            raise ValueError(f"far tile is missing: {path}") from exc
        if hashlib.sha256(payload).hexdigest() != record.get("sha256"):
            raise ValueError(f"far tile hash mismatch: {path}")
        if len(payload) < HEADER.size:
            raise ValueError(f"far tile header is truncated: {path}")
        magic, version, flags, level, x, y, vertices, triangles = HEADER.unpack_from(payload)
        if (magic, version, flags, level, x, y) != (MAGIC, FORMAT_VERSION, 0, record["level"], record["x"], record["y"]):
            raise ValueError(f"far tile header mismatch: {path}")
        expected = HEADER.size + vertices * (3 + 3 + 2 + 2) * 4 + triangles * 3 * 4
        if len(payload) != expected or vertices != record["vertexCount"] or triangles != record["triangleCount"]:
            raise ValueError(f"far tile payload size/count mismatch: {path}")
    if "levels" in manifest:
        declared = manifest.get("levels")
        actual = sorted(observed_levels)
        if declared != actual or manifest.get("minLevel") != actual[0] or manifest.get("maxLevel") != actual[-1]:
            raise ValueError("far manifest LOD level metadata does not match its tiles")
    return manifest


def build_terrain_tile(terrain, kernels, *, level, x, y, origin, size, max_error,
                       samples=33, quantum=None):
    """Sample an offline fast_sources.Terrain and build one native local far tile.

    origin is the projected lower-left corner in the Terrain frame. The coarse RTIN
    lattice uses unsmoothed DEM samples, its companion lattice uses the runtime's
    five-tap smooth filter, and the half-spacing reference drives normal-space error.
    """
    if not isinstance(samples, int) or isinstance(samples, bool) or samples < 3 or samples > 257 or (samples - 1) & (samples - 2):
        raise ValueError("samples must be 2^k + 1 in [3, 257]")
    size = _finite_scalar(size, "tile size", positive=True)
    max_error = _finite_scalar(max_error, "maximum error", nonnegative=True)
    if len(origin) != 2:
        raise ValueError("tile origin must contain projected x and y")
    ox, oy = (_finite_scalar(v, "tile origin") for v in origin)
    spacing = size / (samples - 1)
    axis = np.linspace(0.0, size, samples, dtype=np.float64)
    xx, yy = np.meshgrid(ox + axis, oy + axis)
    points = np.column_stack((xx.ravel(), yy.ravel()))
    elev = np.asarray(terrain.sample(points, smooth=False), dtype=np.float64).reshape(samples, samples)
    full = np.asarray(terrain.sample(points, smooth=True), dtype=np.float64).reshape(samples, samples)
    half_axis = np.linspace(0.0, size, 2 * samples - 1, dtype=np.float64)
    hx, hy = np.meshgrid(ox + half_axis, oy + half_axis)
    reference = np.asarray(terrain.sample(np.column_stack((hx.ravel(), hy.ravel())), smooth=True),
                           dtype=np.float64).reshape(2 * samples - 1, 2 * samples - 1)
    if not (np.isfinite(elev).all() and np.isfinite(full).all() and np.isfinite(reference).all()):
        raise ValueError("terrain sampler returned non-finite elevations")
    mesh = kernels.far_local_mesh(elev, full, reference, (ox, oy), size, spacing,
                                  max_error, quantum=quantum)
    return {
        "level": level, "x": x, "y": y,
        "bounds": [ox, oy, ox + size, oy + size],
        "size": size, "spacing": spacing, "max_error": max_error, "mesh": mesh,
    }


def validate_tile_seams(items, *, tolerance=None, same_level_only=False):
    """Validate shared edge profiles, optionally limiting preflight to equal LODs."""
    import numpy as np

    if tolerance is not None:
        tolerance = _finite_scalar(tolerance, "seam tolerance", nonnegative=True)
    vertical, horizontal = {}, {}

    def add_edge(index, coordinate, side, lo, hi, samples, origin, step, error_budget, skirt_depth, level, tile_key):
        index.setdefault(round(coordinate, 6), {"negative": [], "positive": []})[side].append(
            (lo, hi, samples, origin, step, error_budget, skirt_depth, level, tile_key))

    for item in items:
        bounds, mesh = item.get("bounds"), item.get("mesh")
        if not isinstance(bounds, (list, tuple)) or len(bounds) != 4 or not isinstance(mesh, dict):
            raise ValueError("seam validation requires tile bounds and mesh data")
        x0, y0, x1, y1 = (_finite_scalar(v, "seam tile bound") for v in bounds)
        if x1 <= x0 or y1 <= y0:
            raise ValueError("seam tile bounds must have positive area")
        surface = np.asarray(mesh.get("surface"), dtype=np.float64)
        if surface.ndim != 2 or surface.shape[0] != surface.shape[1] or surface.shape[0] < 2:
            raise ValueError("seam validation requires a square mesh.surface grid")
        if not np.isfinite(surface).all():
            raise ValueError("seam surface contains non-finite elevations")
        n = surface.shape[0]
        if not math.isclose(x1 - x0, y1 - y0, rel_tol=1e-9, abs_tol=1e-6):
            raise ValueError("seam validation requires square tile bounds")
        step = (x1 - x0) / (n - 1)
        error_budget = _finite_scalar(item.get("max_error", 0.0), "seam tile error budget", nonnegative=True)
        skirt_depth = _finite_scalar(mesh.get("skirt_depth"), "seam tile skirt depth", positive=True)
        level = item.get("level")
        tile_key = f"L{level}({item.get('x')},{item.get('y')})"
        add_edge(vertical, x0, "negative", y0, y1, surface[:, 0].copy(), y0, step, error_budget, skirt_depth, level, tile_key)
        add_edge(vertical, x1, "positive", y0, y1, surface[:, -1].copy(), y0, step, error_budget, skirt_depth, level, tile_key)
        add_edge(horizontal, y0, "negative", x0, x1, surface[0, :].copy(), x0, step, error_budget, skirt_depth, level, tile_key)
        add_edge(horizontal, y1, "positive", x0, x1, surface[-1, :].copy(), x0, step, error_budget, skirt_depth, level, tile_key)

    report = {"maxDifference": 0.0, "pairs": 0, "comparedSamples": 0}

    def compare_groups(groups, axis_name):
        for coordinate, sides in groups.items():
            negative = sorted(sides["negative"], key=lambda edge: edge[0])
            positive = sorted(sides["positive"], key=lambda edge: edge[0])
            left = right = 0
            while left < len(negative) and right < len(positive):
                a, b = negative[left], positive[right]
                lo, hi = max(a[0], b[0]), min(a[1], b[1])
                if hi > lo and not (same_level_only and a[7] != b[7]):
                    xa = a[3] + np.arange(len(a[2])) * a[4]
                    xb = b[3] + np.arange(len(b[2])) * b[4]
                    points = np.unique(np.concatenate(([lo, hi], xa, xb)))
                    points = points[(points >= lo - 1e-8) & (points <= hi + 1e-8)]
                    za, zb = np.interp(points, xa, a[2]), np.interp(points, xb, b[2])
                    delta = np.abs(za - zb)
                    worst = int(np.argmax(delta))
                    difference = float(delta[worst])
                    allowed = tolerance if tolerance is not None else max(0.05, 0.25 * (a[5] + b[5]))
                    report["maxDifference"] = max(report["maxDifference"], difference)
                    report["pairs"] += 1
                    report["comparedSamples"] += len(points)
                    if difference > allowed:
                        raise ValueError(
                            f"{axis_name} seam at {coordinate:g}, along {points[worst]:g} m "
                            f"differs by {difference:.3f} m "
                            f"(tile elevations {za[worst]:.3f}/{zb[worst]:.3f} m; "
                            f"allowed {allowed:.3f} m); tiles {a[8]} and {b[8]}")
                    skirt_limit = min(a[6], b[6])
                    if skirt_limit <= difference + 0.05:
                        raise ValueError(
                            f"{axis_name} seam at {coordinate:g} has {skirt_limit:.3f} m skirts "
                            f"for a {difference:.3f} m edge mismatch")
                if a[1] <= b[1]:
                    left += 1
                if b[1] <= a[1]:
                    right += 1

    compare_groups(vertical, "vertical")
    compare_groups(horizontal, "horizontal")
    return report


def build_and_append_terrain_tiles(archive, terrain, kernels, tile_specs, *,
                                   samples=33, quantum=None, generator="earthng-nextgen",
                                   namespace=None, record=None):
    """Build a non-empty tile set in two bounded-memory passes.

    Pass one retains only the sampled surface grids needed for seam checks. Pass two
    rebuilds and serializes one geometry tile at a time, so full RTIN meshes are never
    accumulated for an entire country in RAM. The trade-off is a second DEM/kernel pass.
    """
    specs = list(tile_specs)
    if not specs:
        raise ValueError("cannot write an empty far quadtree pack")

    def build(spec):
        return build_terrain_tile(terrain, kernels, samples=samples, quantum=quantum, **spec)

    # Keep only seam inputs, not positions, normals, UVs and triangle buffers.
    seam_items = []
    for spec in specs:
        item = build(spec)
        mesh = item["mesh"]
        seam_items.append({
            "level": item["level"], "x": item["x"], "y": item["y"],
            "bounds": item["bounds"], "max_error": item["max_error"],
            "mesh": {"surface": mesh["surface"], "skirt_depth": mesh["skirt_depth"],
                     "z_origin": mesh["z_origin"]},
        })
        del item, mesh
    # Equal-LOD boundaries must agree before stitching. Mixed-LOD sampled grids
    # have different spacing, so interpolation here is not a valid seam test.
    validate_tile_seams(seam_items, same_level_only=True)
    # Keep compact seam grids for the second pass. Each rebuilt full mesh is stitched
    # against finer neighbours and immediately serialized, preserving bounded geometry RAM.
    from far_tile_stitch import stitch_tile

    def stitched_tiles():
        for spec in specs:
            item = build(spec)
            yield stitch_tile(item, seam_items)

    # append_tiles consumes this generator incrementally and writes each member as
    # soon as it is encoded; it no longer keeps a second list of all binary payloads.
    return append_tiles(
        archive,
        stitched_tiles(),
        generator=generator,
        namespace=namespace,
        record=record,
    )


DEFAULT_HORIZON_RADIUS = 80_000.0
DEM_FETCH_MARGIN = 150_000.0
REGIONAL_DEM_MARGIN = 20_000.0


def expand_geographic_coverage(frame, coverage, radius=DEFAULT_HORIZON_RADIUS):
    """A rectangular projected-XY footprint around the content coverage.

    This is deliberately independent of OSM features: the returned area is terrain-only.
    The rectangle guarantees a complete square tile lattice can be checked and exported;
    callers must still verify DEM availability for every planned tile before certifying it.
    """
    radius = _finite_scalar(radius, "far horizon radius", nonnegative=True)
    if radius <= 0:
        raise ValueError("far horizon radius must be positive")
    local = []
    for bounds in coverage:
        if len(bounds) != 4:
            raise ValueError("geographic coverage boxes must contain four coordinates")
        west, south, east, north = (
            _finite_scalar(v, "geographic coverage coordinate") for v in bounds)
        if east <= west or north <= south:
            raise ValueError("geographic coverage boxes must have positive area")
        lon = np.array([west, east, west, east], dtype=np.float64)
        lat = np.array([south, south, north, north], dtype=np.float64)
        x, y = frame.local(lon, lat)
        local.append((float(np.min(x)), float(np.min(y)),
                      float(np.max(x)), float(np.max(y))))
    if not local:
        raise ValueError("far terrain requires nonempty content coverage")
    x0 = min(v[0] for v in local) - radius
    y0 = min(v[1] for v in local) - radius
    x1 = max(v[2] for v in local) + radius
    y1 = max(v[3] for v in local) + radius
    x = np.array([x0, x1, x0, x1], dtype=np.float64)
    y = np.array([y0, y0, y1, y1], dtype=np.float64)
    lon, lat = frame.geographic(x, y)
    result = [float(np.min(lon)), float(np.min(lat)),
              float(np.max(lon)), float(np.max(lat))]
    if not all(math.isfinite(v) for v in result) or result[2] <= result[0] or result[3] <= result[1]:
        raise ValueError("expanded far terrain footprint is invalid")
    return [result]


def expand_dem_index(index, radius=DEFAULT_HORIZON_RADIUS, margin=DEM_FETCH_MARGIN):
    """Add terrain-only geographic coverage for global and regional DEM acquisition.

    Providers consume only each entry's geographic coverage; the synthetic entry is never
    written to or used as an OSM source index. Separate margins allow coarse global DEM to cover whole snapped L9 tiles, while high-resolution regional acquisition stays close to the visible horizon.
    """
    radius = _finite_scalar(radius, "far horizon radius", nonnegative=True)
    margin = _finite_scalar(margin, "far DEM fetch margin", nonnegative=True)
    entries = index.get("tiles", {})
    boxes = [entry.get("coverage") for entry in entries.values()
             if isinstance(entry, dict) and isinstance(entry.get("coverage"), (list, tuple))
             and len(entry["coverage"]) == 4]
    if not boxes:
        raise ValueError("cannot expand far DEM coverage without source tile bounds")
    west = min(float(b[0]) for b in boxes)
    south = min(float(b[1]) for b in boxes)
    east = max(float(b[2]) for b in boxes)
    north = max(float(b[3]) for b in boxes)
    from pyproj import Transformer
    forward = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    inverse = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    xs, ys = forward.transform([west, east, west, east], [south, south, north, north])
    # Web Mercator coordinates are enlarged by sec(latitude). Convert the requested
    # ground-distance buffer conservatively, otherwise an "80 km" buffer at Dublin
    # would cover only about 48 km on the ground.
    latitude = min(85.0511287798, max(abs(south), abs(north)))
    scale = max(1e-3, math.cos(math.radians(latitude)))
    pad = (radius + margin) / scale
    lon, lat = inverse.transform([min(xs)-pad, max(xs)+pad, min(xs)-pad, max(xs)+pad],
                                 [min(ys)-pad, min(ys)-pad, max(ys)+pad, max(ys)+pad])
    lat = np.asarray(lat, dtype=np.float64)
    mercator_limit = 85.0511287798
    if float(np.min(lat)) < -mercator_limit or float(np.max(lat)) > mercator_limit:
        raise ValueError("far DEM footprint extends beyond the global Mercator elevation coverage")
    expanded = [float(np.min(lon)), float(np.min(lat)),
                float(np.max(lon)), float(np.max(lat))]
    result = dict(index)
    result["tiles"] = dict(entries)
    result["tiles"]["__nextgen_far_dem__"] = {"coverage": expanded}
    return result


def plan_coverage_tiles(coverage, *, level=4, max_tiles=250_000):
    """Return a deterministic, deduplicated tile lattice intersecting local XY coverage.

    Coverage boxes are [min_x, min_y, max_x, max_y] in the region's projected frame.
    Tile keys use the same global 256 m quadtree lattice as far_quadtree.lua. This first
    country-builder slice deliberately plans one coarse level: generating every level
    across an entire country would multiply DEM work by roughly 4/3 per finer level and
    produce an impractical archive. Fine near-field levels are a separate streaming step.
    """
    if isinstance(level, bool) or not isinstance(level, int) or level < 0 or level > 9:
        raise ValueError("coverage tile level must be an integer in [0, 9]")
    if isinstance(max_tiles, bool) or not isinstance(max_tiles, int) or max_tiles < 1:
        raise ValueError("max_tiles must be a positive integer")
    size = 256.0 * (2 ** level)
    boxes = []
    for box in coverage:
        if len(box) != 4:
            raise ValueError("coverage boxes must contain four coordinates")
        values = [_finite_scalar(v, "coverage coordinate") for v in box]
        if values[2] <= values[0] or values[3] <= values[1]:
            raise ValueError("coverage boxes must have positive area")
        boxes.append(values)
    keys = set()
    for x0, y0, x1, y1 in boxes:
        i0, i1 = math.floor(x0 / size), math.ceil(x1 / size) - 1
        j0, j1 = math.floor(y0 / size), math.ceil(y1 / size) - 1
        count = (i1 - i0 + 1) * (j1 - j0 + 1)
        if count < 0 or len(keys) + count > max_tiles * 2:
            raise ValueError("coverage expands beyond the configured tile planning limit")
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                keys.add((i, j))
                if len(keys) > max_tiles:
                    raise ValueError(f"coverage requires more than {max_tiles} far tiles at level {level}")
    return [
        {"level": level, "x": i, "y": j,
         "origin": (i * size, j * size), "size": size,
         "max_error": max(0.5, size / 2048.0)}
        for i, j in sorted(keys, key=lambda key: (key[1], key[0]))
    ]


def plan_geographic_coverage(frame, coverage, *, level=4, max_tiles=250_000):
    """Convert lon/lat coverage boxes to the region frame, then plan the global XY lattice."""
    local = []
    for box in coverage:
        if len(box) != 4:
            raise ValueError("geographic coverage boxes must contain four coordinates")
        lon0, lat0, lon1, lat1 = (_finite_scalar(v, "geographic coverage coordinate") for v in box)
        if lon1 <= lon0 or lat1 <= lat0:
            raise ValueError("geographic coverage boxes must have positive area")
        lon = np.array([lon0, lon1, lon0, lon1], dtype=np.float64)
        lat = np.array([lat0, lat0, lat1, lat1], dtype=np.float64)
        x, y = frame.local(lon, lat)
        # Anchor the quadtree lattice in projected world coordinates, not each region's
        # arbitrary local origin. Adjacent regions in the same CRS then share tile keys.
        cx, cy = float(getattr(frame, "cx", 0.0)), float(getattr(frame, "cy", 0.0))
        local.append([float(np.min(x)) + cx, float(np.min(y)) + cy,
                      float(np.max(x)) + cx, float(np.max(y)) + cy])
    cx, cy = float(getattr(frame, "cx", 0.0)), float(getattr(frame, "cy", 0.0))
    planned = plan_coverage_tiles(local, level=level, max_tiles=max_tiles)
    for spec in planned:
        spec["origin"] = (spec["origin"][0] - cx, spec["origin"][1] - cy)
    return planned
