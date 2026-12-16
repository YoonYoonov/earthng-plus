#!/usr/bin/env python3
"""Parallel technical validator for BeamNG vegetation assets.

Reads ZIP members in place; never extracts, edits, or repacks game archives.
Uses only the Python standard library. DAE geometry is parsed and checked;
opaque CDAE payloads are reported as requiring a format-aware/in-game check.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import posixpath
import re
import struct
import sys
import time
import zipfile
import zlib
import gzip
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_GAME_ROOT = Path(r"E:\SteamLibrary\steamapps\common\BeamNG.drive")
DEFAULT_DB_ROOT = Path(__file__).resolve().parent / "BeamNG_Vegetation_Asset_DB"
MODEL_ROLES = {"tree_candidate", "shrub_or_bush", "deadwood_or_dead_tree",
               "groundcover", "vine", "specialized_plant"}
REF_RE = re.compile(r"""(?i)(?:[A-Za-z0-9_$ .()+@~-]+[\\/])*[A-Za-z0-9_$ .()+@~-]+\.(?:dae|cdae|dds|png|jpe?g|tiff?|tga|json|cs|materials?|forest4?|prefab|link)""")
MAX_DAE_BYTES = 256 * 1024 * 1024
MAX_TEXT_BYTES = 32 * 1024 * 1024
MAX_SELF_INTERSECT_VERTS = 256

def norm(p: str) -> str:
    p = p.replace("\\", "/").strip().strip('"').strip("'")
    while p.startswith("./"):
        p = p[2:]
    return re.sub(r"/+", "/", p).lstrip("/")

def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def latest_inventory(root: Path) -> Path:
    dirs = sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True) if root.exists() else []
    for p in dirs:
        if (p / "vegetation_models_reviewed.csv").exists():
            return p
    raise FileNotFoundError(f"No reviewed Phase 1 inventory found under {root}")

def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()

def parse_dae(data: bytes) -> dict[str, Any]:
    """Validate Collada geometry/index streams without constructing a renderer."""
    result = {
        "status": "verified", "geometry_count": 0, "mesh_count": 0,
        "source_count": 0, "primitive_count": 0, "polygon_count": 0,
        "triangle_count": 0, "vertex_count": 0, "bad_index_count": 0,
        "degenerate_triangle_count": 0, "degenerate_triangle_details": [], "degenerate_triangle_details_truncated": False, "nonfinite_position_count": 0,
        "self_intersect_polygon_count": 0, "warnings": []
    }
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        return {**result, "status": "invalid_geometry", "error": f"XML parse error: {exc}"}

    id_map = {e.attrib.get("id"): e for e in root.iter() if e.attrib.get("id")}
    geometries = [e for e in root.iter() if local_name(e.tag) == "geometry"]
    result["geometry_count"] = len(geometries)
    for geometry in geometries:
        mesh = next((e for e in geometry if local_name(e.tag) == "mesh"), None)
        if mesh is None:
            continue
        result["mesh_count"] += 1
        sources: dict[str, tuple[list[float], int]] = {}
        for src in (e for e in mesh if local_name(e.tag) == "source"):
            sid = src.attrib.get("id", "")
            arr = next((e for e in src if local_name(e.tag) in {"float_array", "double_array"}), None)
            if arr is None:
                continue
            try:
                vals = [float(x) for x in (arr.text or "").split()]
            except ValueError:
                result["warnings"].append(f"non-numeric source array: {sid}")
                continue
            accessor = next((e for e in src.iter() if local_name(e.tag) == "accessor"), None)
            stride = int(accessor.attrib.get("stride", "1")) if accessor is not None else 1
            if stride < 1:
                result["warnings"].append(f"invalid accessor stride: {sid}")
                continue
            sources[sid] = (vals, stride)
        result["source_count"] += len(sources)

        vertices_map: dict[str, str] = {}
        for ve in (e for e in mesh if local_name(e.tag) == "vertices"):
            for inp in (x for x in ve if local_name(x.tag) == "input"):
                if inp.attrib.get("semantic", "").upper() == "POSITION":
                    vertices_map[ve.attrib.get("id", "")] = inp.attrib.get("source", "").lstrip("#")

        position_ids = set(vertices_map.values())
        for primitive in (e for e in mesh if local_name(e.tag) in {"triangles", "polylist", "polygons", "trifans", "tristrips"}):
            for inp in (e for e in primitive if local_name(e.tag) == "input"):
                if inp.attrib.get("semantic", "").upper() == "POSITION":
                    position_ids.add(inp.attrib.get("source", "").lstrip("#"))
        for sid in position_ids:
            if sid in sources:
                vals, stride = sources[sid]
                if stride >= 3:
                    count = len(vals) // stride
                    result["vertex_count"] += count
                    result["nonfinite_position_count"] += sum(
                        1 for i in range(count)
                        if not all(math.isfinite(v) for v in vals[i*stride:i*stride+3])
                    )

        def position_source(inputs: list[ET.Element]) -> tuple[str | None, int]:
            for inp in inputs:
                semantic = inp.attrib.get("semantic", "").upper()
                source = inp.attrib.get("source", "").lstrip("#")
                if semantic == "VERTEX":
                    source = vertices_map.get(source, source)
                    return source, int(inp.attrib.get("offset", "0"))
                if semantic == "POSITION":
                    return source, int(inp.attrib.get("offset", "0"))
            return None, 0

        def point(source_id: str | None, index: int):
            if source_id not in sources or index < 0:
                return None
            vals, stride = sources[source_id]
            start = index * stride
            if start + min(3, stride) > len(vals) or stride < 3:
                return None
            p = vals[start:start + 3]
            if not all(math.isfinite(v) for v in p):
                result["nonfinite_position_count"] += 1
                return None
            return (p[0], p[1], p[2])

        def check_triangle(src: str | None, tri: tuple[int, int, int], geometry_id: str, primitive_kind: str, primitive_index: int, triangle_index: int):
            result["triangle_count"] += 1
            pts = [point(src, i) for i in tri]
            if any(p is None for p in pts):
                result["bad_index_count"] += 1
                return
            a, b, c = pts
            ab = (b[0]-a[0], b[1]-a[1], b[2]-a[2])
            ac = (c[0]-a[0], c[1]-a[1], c[2]-a[2])
            cross = (ab[1]*ac[2]-ab[2]*ac[1],
                     ab[2]*ac[0]-ab[0]*ac[2],
                     ab[0]*ac[1]-ab[1]*ac[0])
            cross_norm_sq = sum(v*v for v in cross)
            if cross_norm_sq <= 1e-24:
                result["degenerate_triangle_count"] += 1
                edge_sq = [sum((pts[j][k] - pts[i][k])**2 for k in range(3)) for i, j in ((0, 1), (1, 2), (2, 0))]
                max_edge_sq = max(edge_sq)
                same_index = len(set(tri)) < 3
                same_position = (a == b or b == c or c == a)
                relative_area_ratio = math.sqrt(cross_norm_sq) / max_edge_sq if max_edge_sq > 0 else 0.0
                classification = ("repeated_vertex_index" if same_index else "repeated_vertex_position" if same_position else "zero_size_triangle" if max_edge_sq == 0 else "near_collinear_or_tiny_area")
                if len(result["degenerate_triangle_details"]) < 50:
                    result["degenerate_triangle_details"].append({
                    "geometry_id": geometry_id, "primitive_kind": primitive_kind,
                    "primitive_index": primitive_index, "triangle_index": triangle_index,
                    "vertex_indices": list(tri), "vertex_a": list(a), "vertex_b": list(b), "vertex_c": list(c),
                    "cross_norm_sq": cross_norm_sq, "max_edge_length": math.sqrt(max_edge_sq),
                    "relative_area_ratio": relative_area_ratio, "classification": classification,
                })
                else:
                    result["degenerate_triangle_details_truncated"] = True

        for primitive_index, prim in enumerate(e for e in mesh if local_name(e.tag) in {"triangles", "polylist", "polygons", "trifans", "tristrips"}):
            kind = local_name(prim.tag)
            result["primitive_count"] += 1
            inputs = [e for e in prim if local_name(e.tag) == "input"]
            src, pos_offset = position_source(inputs)
            stride = max([int(i.attrib.get("offset", "0")) for i in inputs] + [0]) + 1
            p_nodes = [e for e in prim if local_name(e.tag) == "p"]
            if kind == "polygons":
                p_nodes += [x for x in prim if local_name(x.tag) == "ph"]
            raw_polys = []
            for pn in p_nodes:
                try:
                    raw_polys.append([int(x) for x in (pn.text or "").split()])
                except ValueError:
                    result["warnings"].append("non-integer polygon index")
            if kind == "polylist":
                vc = next((e for e in prim if local_name(e.tag) == "vcount"), None)
                try:
                    counts = [int(x) for x in (vc.text or "").split()] if vc is not None else []
                    flat = raw_polys[0] if raw_polys else []
                    cursor = 0
                    for n in counts:
                        nslots = n * stride
                        if n < 3 or cursor + nslots > len(flat):
                            result["bad_index_count"] += 1
                            break
                        raw_polys.append(flat[cursor:cursor+nslots])
                        cursor += nslots
                    if cursor != len(flat):
                        result["bad_index_count"] += 1
                    raw_polys = raw_polys[1:] if len(raw_polys) > 1 else raw_polys
                except (ValueError, TypeError):
                    result["warnings"].append("invalid polylist vcount")
            for polygon_index, flat in enumerate(raw_polys):
                if stride < 1 or len(flat) % stride:
                    result["bad_index_count"] += 1
                    continue
                indices = [flat[i + pos_offset] for i in range(0, len(flat), stride)]
                n = len(indices)
                if n < 3:
                    result["bad_index_count"] += 1
                    continue
                result["polygon_count"] += 1
                for idx in indices:
                    if src not in sources or idx < 0 or idx * sources[src][1] + 2 >= len(sources[src][0]):
                        result["bad_index_count"] += 1
                if kind == "triangles":
                    if n % 3:
                        result["bad_index_count"] += 1
                    for i in range(0, n - 2, 3):
                        check_triangle(src, (indices[i], indices[i+1], indices[i+2]), geometry.attrib.get("id", ""), kind, primitive_index, i // 3)
                elif kind == "trifans":
                    for i in range(1, n-1):
                        check_triangle(src, (indices[0], indices[i], indices[i+1]), geometry.attrib.get("id", ""), kind, primitive_index, i - 1)
                elif kind == "tristrips":
                    for i in range(n-2):
                        tri = (indices[i], indices[i+1], indices[i+2]) if i % 2 == 0 else (indices[i+1], indices[i], indices[i+2])
                        check_triangle(src, tri, geometry.attrib.get("id", ""), kind, primitive_index, i)
                else:
                    for i in range(1, n-1):
                        check_triangle(src, (indices[0], indices[i], indices[i+1]), geometry.attrib.get("id", ""), kind, primitive_index, i - 1)
                # Expensive 2D self-intersection check only for small non-triangle polygons.
                if kind in {"polylist", "polygons"} and 3 < n <= MAX_SELF_INTERSECT_VERTS:
                    pts = [point(src, i) for i in indices]
                    if all(p is not None for p in pts):
                        nx = ny = nz = 0.0
                        for i, p in enumerate(pts):
                            q = pts[(i+1) % n]
                            nx += (p[1]-q[1])*(p[2]+q[2])
                            ny += (p[2]-q[2])*(p[0]+q[0])
                            nz += (p[0]-q[0])*(p[1]+q[1])
                        drop = max(range(3), key=lambda k: abs((nx, ny, nz)[k]))
                        xy = [tuple(v for k, v in enumerate(p) if k != drop) for p in pts]
                        def orient(a,b,c):
                            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                        def intersects(a,b,c,d):
                            o1,o2,o3,o4=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
                            return o1*o2 < -1e-18 and o3*o4 < -1e-18
                        hit = False
                        for i in range(n):
                            for j in range(i+1,n):
                                if j in {i, (i+1)%n} or i == (j+1)%n:
                                    continue
                                if intersects(xy[i], xy[(i+1)%n], xy[j], xy[(j+1)%n]):
                                    hit = True
                                    break
                            if hit:
                                break
                        if hit:
                            result["self_intersect_polygon_count"] += 1
    if result["mesh_count"] == 0:
        result["status"] = "no_mesh_geometry"
        result["warnings"].append("No Collada mesh geometry element found")
    elif result["bad_index_count"] or result["nonfinite_position_count"] or result["self_intersect_polygon_count"]:
        result["status"] = "invalid_geometry"
    elif result["degenerate_triangle_count"]:
        result["status"] = "warning"
    return result

def texture_info(data: bytes, ext: str) -> dict[str, Any]:
    ext = ext.lower()
    out = {"status": "verified", "width": None, "height": None, "format": ext.lstrip(".")}
    try:
        if ext == ".dds":
            if len(data) < 128 or data[:4] != b"DDS ":
                raise ValueError("invalid DDS magic/header")
            h, w = struct.unpack_from("<II", data, 12)
            if not w or not h:
                raise ValueError("zero DDS dimensions")
            out.update(width=w, height=h)
        elif ext == ".png":
            if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError("invalid PNG signature")
            w, h = struct.unpack_from(">II", data, 16)
            if not w or not h:
                raise ValueError("zero PNG dimensions")
            out.update(width=w, height=h)
        elif ext in {".jpg", ".jpeg"}:
            if len(data) < 4 or data[:2] != b"\xff\xd8":
                raise ValueError("invalid JPEG signature")
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xff:
                    i += 1
                    continue
                marker = data[i+1]
                i += 2
                if marker in {0xd8, 0xd9} or 0xd0 <= marker <= 0xd7:
                    continue
                if i + 2 > len(data):
                    break
                seglen = int.from_bytes(data[i:i+2], "big")
                if seglen < 2 or i + seglen > len(data):
                    break
                if marker in {0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}:
                    h,w = struct.unpack_from(">HH", data, i+3)
                    out.update(width=w, height=h)
                    break
                i += seglen
            if out["width"] is None:
                raise ValueError("JPEG dimensions not found in header")
        elif ext in {".tif", ".tiff"}:
            if data[:2] not in {b"II", b"MM"} or len(data) < 8:
                raise ValueError("invalid TIFF header")
            out["status"] = "header_only"
        elif ext == ".tga":
            if len(data) < 18:
                raise ValueError("truncated TGA header")
            w,h = struct.unpack_from("<HH", data, 12)
            if not w or not h:
                raise ValueError("zero TGA dimensions")
            out.update(width=w, height=h)
        else:
            out["status"] = "header_only"
    except Exception as exc:
        out.update(status="invalid_texture", error=str(exc))
    return out

def text_references(data: bytes) -> list[str]:
    txt = data.decode("utf-8-sig", errors="ignore")
    return sorted({norm(m.group(0)) for m in REF_RE.finditer(txt)})

def level_scope(path: str) -> str:
    match = re.match(r"(?i)^(levels/[^/]+)/", norm(path))
    return match.group(1).lower() if match else ""

def finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))

def shape_path_match(shape_file: str, scope: str, available_paths: set[str]) -> str | None:
    """Resolve an exact VFS path, then a level-root-relative path."""
    raw = norm(shape_file).lower()
    if not raw:
        return None
    if raw in available_paths:
        return raw
    if scope and not raw.startswith("levels/"):
        relative = posixpath.normpath(f"{scope}/{raw}").lower()
        if relative in available_paths:
            return relative
    return None

def managed_item_matches(index: dict[tuple[str, str], list[dict[str, Any]]],
                         scope: str, forest_type: str) -> list[dict[str, Any]]:
    """Match BeamNG forest type to internalName within a level, case-insensitively."""
    return index.get((scope, forest_type.casefold()), [])


def managed_item_name_candidates(items: list[dict[str, Any]], scope: str,
                                 forest_type: str) -> list[dict[str, Any]]:
    """Find diagnostic JSON key/name candidates without treating them as valid type links."""
    target = forest_type.casefold()
    candidates = []
    for item in items:
        if item.get("level_scope", "") != scope:
            continue
        matched_by = [
            field for field in ("json_key", "name")
            if isinstance(item.get(field), str) and item[field].casefold() == target
        ]
        if matched_by:
            candidates.append({"definition": item, "matched_by": "+".join(matched_by)})
    return candidates


def parse_managed_item_cs(data: bytes, path: str) -> list[dict[str, Any]]:
    """Parse legacy TorqueScript ForestItemData datablocks used as JSON fallback."""
    source = data.decode("utf-8-sig", errors="replace")
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL)
    source = re.sub(r"(?m)//.*$", "", source)
    pattern = re.compile(
        r"(?is)\bdatablock\s+(?:TS)?ForestItemData\s*\(\s*([^)]+?)\s*\)\s*\{(.*?)\}\s*;?"
    )
    rows = []
    for match in pattern.finditer(source):
        datablock_name, body = match.group(1).strip().strip('"\'') , match.group(2)
        def field(name: str) -> str:
            found = re.search(rf"""(?is)\b{re.escape(name)}\s*=\s*["']([^"']*)["']\s*;""", body)
            return found.group(1).strip() if found else ""
        internal, shape = field("internalName"), field("shapeFile")
        errors = []
        if not internal:
            errors.append("missing_or_invalid_internalName")
        if not shape:
            errors.append("missing_or_invalid_shapeFile")
        rows.append({
            "path": path, "internal_name": internal, "class": "ForestItemData",
            "shape_file": norm(shape) if shape else "", "status": "invalid_definition" if errors else "parsed",
            "error": ";".join(errors), "level_scope": level_scope(path),
            "format": "legacy_cs", "datablock_name": datablock_name,
        })
    if not rows:
        raise ValueError("no ForestItemData datablocks found in managedItemData.cs")
    return rows

def parse_managed_item_json(data: bytes, path: str) -> list[dict[str, Any]]:
    obj = json.loads(data.decode("utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError("managedItemData root must be a JSON object")
    rows = []
    for json_key, value in obj.items():
        if not isinstance(value, dict):
            continue
        internal, shape, klass = value.get("internalName"), value.get("shapeFile"), value.get("class", "")
        item_name = value.get("name", "")
        errors = []
        if not isinstance(internal, str) or not internal.strip():
            errors.append("missing_or_invalid_internalName")
        if not isinstance(shape, str) or not shape.strip():
            errors.append("missing_or_invalid_shapeFile")
        class_case_warning = bool(klass) and isinstance(klass, str) and klass.casefold() in {
            "forestitemdata", "tsforestitemdata"
        } and klass not in {"ForestItemData", "TSForestItemData"}
        if klass and not (isinstance(klass, str) and klass in {"ForestItemData", "TSForestItemData"}):
            if not class_case_warning:
                errors.append("unsupported_class:" + str(klass))
        rows.append({"path": path, "json_key": str(json_key),
                     "name": item_name.strip() if isinstance(item_name, str) else "",
                     "internal_name": internal.strip() if isinstance(internal, str) else "",
                     "class": klass, "shape_file": norm(shape) if isinstance(shape, str) else "",
                     "status": ("invalid_definition" if errors else
                                "parsed_with_class_case_warning" if class_case_warning else "parsed"),
                     "error": ";".join(errors), "level_scope": level_scope(path)})
    return rows

def parse_forest_jsonl(data: bytes, path: str):
    summary = {"path": path, "status": "parsed", "placement_count": 0, "valid_placements": 0,
               "invalid_placement_lines": 0, "unique_type_count": 0, "unresolved_type_count": 0,
               "ambiguous_type_count": 0, "missing_shape_count": 0, "error": "", "level_scope": level_scope(path)}
    type_counts = Counter()
    line_errors = []
    for line_no, raw in enumerate(data.decode("utf-8-sig").splitlines(), 1):
        if not raw.strip():
            continue
        summary["placement_count"] += 1
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            summary["invalid_placement_lines"] += 1
            line_errors.append({"path": path, "line": line_no, "error": "invalid_json:" + exc.msg, "raw_excerpt": raw[:240]})
            continue
        problems = []
        if not isinstance(item, dict):
            problems.append("line_is_not_object")
            item = {}
        item_type = item.get("type")
        if not isinstance(item_type, str) or not item_type.strip():
            problems.append("missing_or_invalid_type")
        else:
            type_counts[item_type.strip()] += 1
        pos, rotation, scale = item.get("pos"), item.get("rotationMatrix"), item.get("scale")
        if not isinstance(pos, list) or len(pos) != 3 or not all(finite_number(v) for v in pos):
            problems.append("pos_must_be_three_finite_numbers")
        if not isinstance(rotation, list) or len(rotation) != 9 or not all(finite_number(v) for v in rotation):
            problems.append("rotationMatrix_must_be_nine_finite_numbers")
        if not finite_number(scale) or float(scale) <= 0:
            problems.append("scale_must_be_a_positive_finite_number")
        if problems:
            summary["invalid_placement_lines"] += 1
            line_errors.append({"path": path, "line": line_no, "error": ";".join(problems), "raw_excerpt": raw[:240]})
        else:
            summary["valid_placements"] += 1
    summary["unique_type_count"] = len(type_counts)
    type_rows = [{"forest_path": path, "level_scope": summary["level_scope"], "type": t, "instance_count": n}
                 for t, n in sorted(type_counts.items())]
    if summary["invalid_placement_lines"]:
        summary["status"] = "invalid_placements"
    return summary, type_rows, line_errors

def inspect_archive(task: dict[str, Any]) -> dict[str, Any]:
    archive = task["archive"]
    path = task["zip_path"]
    results = {"archive": archive, "models": [], "definitions": [], "materials": [],
               "textures": [], "dependencies": [], "errors": [], "managed_items": [],
               "forest_types": [], "forest_line_errors": [], "geometry_warnings": [], "shape_paths": [], "managed_item_json_scopes": []}
    try:
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            index = {norm(i.filename).lower(): i for i in infos if not i.is_dir()}
            results["shape_paths"] = [norm(i.filename).lower() for i in infos
                                      if not i.is_dir() and PurePosixPath(i.filename).suffix.lower() in {".dae", ".cdae"}]
            def read_member(name: str, max_bytes: int):
                info = index.get(norm(name).lower())
                if info is None:
                    return None, "not_found_in_archive"
                if info.file_size > max_bytes:
                    return None, f"too_large:{info.file_size}"
                try:
                    return zf.read(info), None
                except Exception as exc:
                    return None, f"read_error:{type(exc).__name__}:{exc}"

            for name in task["models"]:
                ext = PurePosixPath(name).suffix.lower()
                if ext == ".dae":
                    data, err = read_member(name, MAX_DAE_BYTES)
                    if err:
                        results["models"].append({"path": name, "status": "unreadable", "error": err})
                    else:
                        checked = parse_dae(data)
                        for detail in checked.get("degenerate_triangle_details", []):
                            results["geometry_warnings"].append({"archive": archive, "path": name, **detail})
                        results["models"].append({"path": name, "size_bytes": len(data), **checked})
                else:
                    # CDAE is a compiled/cache format, not assumed to be XML.
                    data, err = read_member(name, MAX_DAE_BYTES)
                    status = "opaque_cdae_requires_format_aware_validation"
                    detail = err or "CDAE payload not decoded; paired DAE is validated separately"
                    if data:
                        probe = data
                        for decoder in (gzip.decompress, zlib.decompress):
                            try:
                                probe = decoder(data)
                                break
                            except Exception:
                                pass
                        if probe.lstrip().startswith(b"<?xml") or probe.lstrip().startswith(b"<COLLADA"):
                            checked = parse_dae(probe)
                            for detail in checked.get("degenerate_triangle_details", []):
                                results["geometry_warnings"].append({"archive": archive, "path": name, **detail})
                            results["models"].append({"path": name, "size_bytes": len(data), "cdae_decoded": True, **checked})
                            continue
                    results["models"].append({"path": name, "status": status, "note": detail})

            managed_json_names = [i.filename for i in infos if not i.is_dir()
                                  and PurePosixPath(i.filename).name.lower() == "manageditemdata.json"]
            managed_cs_names = [i.filename for i in infos if not i.is_dir()
                                and PurePosixPath(i.filename).name.lower() == "manageditemdata.cs"]
            results["managed_item_json_scopes"].extend(level_scope(name) for name in managed_json_names)
            for managed_name in managed_json_names:
                data, err = read_member(managed_name, MAX_TEXT_BYTES)
                if err:
                    results["managed_items"].append({"path": managed_name, "internal_name": "", "class": "",
                        "shape_file": "", "status": "unreadable", "error": err, "level_scope": level_scope(managed_name)})
                    continue
                try:
                    results["managed_items"].extend(parse_managed_item_json(data, managed_name))
                except Exception as exc:
                    results["managed_items"].append({"path": managed_name, "internal_name": "", "class": "",
                        "shape_file": "", "status": "parse_error", "error": f"{type(exc).__name__}: {exc}",
                        "level_scope": level_scope(managed_name)})

            for managed_name in managed_cs_names:
                data, err = read_member(managed_name, MAX_TEXT_BYTES)
                if err:
                    results["managed_items"].append({"path": managed_name, "internal_name": "", "class": "ForestItemData",
                        "shape_file": "", "status": "unreadable", "error": err, "level_scope": level_scope(managed_name),
                        "format": "legacy_cs", "datablock_name": ""})
                    continue
                try:
                    results["managed_items"].extend(parse_managed_item_cs(data, managed_name))
                except Exception as exc:
                    results["managed_items"].append({"path": managed_name, "internal_name": "", "class": "ForestItemData",
                        "shape_file": "", "status": "parse_error", "error": f"{type(exc).__name__}: {exc}",
                        "level_scope": level_scope(managed_name), "format": "legacy_cs", "datablock_name": ""})

            for name in task["definitions"]:
                data, err = read_member(name, MAX_TEXT_BYTES)
                if err:
                    row = {"path": name, "status": "unreadable", "placement_count": 0, "valid_placements": 0,
                           "invalid_placement_lines": 0, "unique_type_count": 0, "unresolved_type_count": 0,
                           "ambiguous_type_count": 0, "missing_shape_count": 0, "error": err, "level_scope": level_scope(name)}
                else:
                    try:
                        row, type_rows, line_errors = parse_forest_jsonl(data, name)
                        results["forest_types"].extend(type_rows)
                        results["forest_line_errors"].extend(line_errors)
                    except Exception as exc:
                        row = {"path": name, "status": "parse_error", "placement_count": 0, "valid_placements": 0,
                               "invalid_placement_lines": 0, "unique_type_count": 0, "unresolved_type_count": 0,
                               "ambiguous_type_count": 0, "missing_shape_count": 0,
                               "error": f"{type(exc).__name__}: {exc}", "level_scope": level_scope(name)}
                results["definitions"].append(row)

            for name in task["materials"]:
                data, err = read_member(name, MAX_TEXT_BYTES)
                row = {"path": name}
                if err:
                    row.update(status="unreadable", error=err)
                else:
                    refs = text_references(data)
                    missing = [r for r in refs if r.lower() not in index]
                    row.update(status="parsed", reference_count=len(refs),
                               same_archive_refs=len(refs)-len(missing), unresolved_refs=";".join(missing))
                    for ref in refs:
                        results["dependencies"].append({"source": name, "reference": ref,
                            "same_archive": "yes" if ref.lower() in index else "no"})
                results["materials"].append(row)

            for name in task["textures"]:
                data, err = read_member(name, 64 * 1024 * 1024)
                if err:
                    results["textures"].append({"path": name, "status": "unreadable", "error": err})
                else:
                    results["textures"].append({"path": name, "size_bytes": len(data),
                                                **texture_info(data, PurePosixPath(name).suffix)})
    except Exception as exc:
        results["errors"].append(f"{type(exc).__name__}: {exc}")
    return results

def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def main() -> int:
    ap = argparse.ArgumentParser(description="Parallel BeamNG vegetation asset validator")
    ap.add_argument("--game-root", type=Path, default=DEFAULT_GAME_ROOT,
                    help="BeamNG.drive installation root")
    ap.add_argument("--inventory-dir", type=Path, default=None,
                    help="Phase 1 inventory timestamp folder (auto-detect latest by default)")
    ap.add_argument("--output-dir", type=Path, default=None,
                    help="Output folder (default: inventory-dir/phase2_validation)")
    ap.add_argument("--workers", type=int, default=0,
                    help="Worker processes; 0 uses all logical CPUs")
    ap.add_argument("--limit-archives", type=int, default=0,
                    help="Debug only: process first N archives")
    args = ap.parse_args()

    inv = args.inventory_dir or latest_inventory(DEFAULT_DB_ROOT)
    out = args.output_dir or (inv / "phase2_validation")
    out.mkdir(parents=True, exist_ok=True)
    models_csv = inv / "vegetation_models_reviewed.csv"
    forest_csv = inv / "vegetation_forest_definitions_reviewed.csv"
    material_csv = inv / "vegetation_material_dependencies_reviewed.csv"
    texture_csv = inv / "vegetation_textures_reviewed.csv"
    for p in (models_csv, forest_csv, material_csv, texture_csv):
        if not p.exists():
            raise FileNotFoundError(f"Required Phase 1 inventory file missing: {p}")

    tasks: dict[str, dict[str, Any]] = {}
    def task_for(archive: str):
        if archive not in tasks:
            zip_path = args.game_root / archive
            tasks[archive] = {"archive": archive, "zip_path": str(zip_path),
                              "models": set(), "definitions": set(), "materials": set(), "textures": set()}
        return tasks[archive]

    for row in read_csv(models_csv):
        if row.get("ModelRole") in MODEL_ROLES and row.get("InventoryClass", "").lower() not in {"exclude_nonvegetation", "exclude_helper"}:
            task_for(row["Archive"])["models"].add(norm(row["ModelPath"]))
    for row in read_csv(forest_csv):
        if row.get("NameHeuristicClass", "").lower() != "obvious_nonplant_name":
            task_for(row["Archive"])["definitions"].add(norm(row["DefinitionPath"]))
    for row in read_csv(material_csv):
        if row.get("SourceArchive") and row.get("SourceEntry"):
            task_for(row["SourceArchive"])["materials"].add(norm(row["SourceEntry"]))
            ref = norm(row.get("Reference", ""))
            if ref and PurePosixPath(ref).suffix.lower() in {".dds", ".png", ".jpg", ".jpeg", ".tga", ".tif", ".tiff"}:
                # The dependency's path is often VFS-rooted, not relative to the source ZIP.
                task_for(row["SourceArchive"])["textures"].add(ref)
    for row in read_csv(texture_csv):
        # Candidate textures are checked in their own source archive.
        task_for(row["Archive"])["textures"].add(norm(row["TexturePath"]))

    # Include every content ZIP so shapeFile references can resolve against assets
    # outside the vegetation-candidate shortlist as well.
    content_root = args.game_root / "content"
    if content_root.is_dir():
        for zip_path in sorted(content_root.rglob("*.zip")):
            archive = zip_path.relative_to(args.game_root).as_posix()
            task_for(archive)

    work = []
    for t in tasks.values():
        for key in ("models", "definitions", "materials", "textures"):
            t[key] = sorted(t[key])
        if Path(t["zip_path"]).is_file():
            work.append(t)
        else:
            # Missing source archive is a real inventory/environment issue, not a worker crash.
            pass
    if args.limit_archives:
        work = work[:args.limit_archives]
    workers = args.workers if args.workers > 0 else (os.cpu_count() or 1)
    workers = max(1, min(workers, len(work) or 1))
    print(f"Inventory: {inv}")
    print(f"Archives queued: {len(work)} / {len(tasks)}")
    print(f"Workers: {workers} (logical CPUs detected: {os.cpu_count() or 1})")
    print("Reading archives in place; no extraction or game-file modification.")

    started = time.perf_counter()
    aggregate = {"models": [], "definitions": [], "materials": [], "textures": [],
                 "dependencies": [], "errors": [], "managed_items": [], "forest_types": [],
                 "forest_line_errors": [], "geometry_warnings": [], "shape_paths": [], "managed_item_json_scopes": []}
    cache_path = out / "validation_cache.json"
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    except (OSError, json.JSONDecodeError):
        cache = {}
    next_cache = {}
    pending = []
    reused = 0
    def fingerprint(task):
        st = Path(task["zip_path"]).stat()
        return {"size": st.st_size, "mtime_ns": st.st_mtime_ns, "validator_version": 9}
    def merge_result(result):
        for key in aggregate:
            aggregate[key].extend(result.get(key, []))
        if result.get("errors"):
            aggregate["errors"].extend({"archive": result["archive"], "error": e} for e in result["errors"])
    for task in work:
        fp = fingerprint(task)
        cached = cache.get(task["archive"], {})
        if cached.get("fingerprint") == fp and isinstance(cached.get("result"), dict):
            merge_result(cached["result"])
            next_cache[task["archive"]] = cached
            reused += 1
        else:
            pending.append((task, fp))
    completed = reused
    print(f"Cached archives reused: {reused}; changed/new archives: {len(pending)}")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(inspect_archive, task): (task["archive"], fp)
                   for task, fp in pending}
        for fut in as_completed(futures):
            archive, fp = futures[fut]
            try:
                result = fut.result()
                merge_result(result)
                next_cache[archive] = {"fingerprint": fp, "result": result}
            except Exception as exc:
                aggregate["errors"].append({"archive": archive, "error": f"{type(exc).__name__}: {exc}"})
            completed += 1
            if completed % 5 == 0 or completed == len(work):
                elapsed = time.perf_counter() - started
                rate = completed / elapsed if elapsed else 0
                print(f"[{completed}/{len(work)}] {rate:.1f} archives/s")
    cache_path.write_text(json.dumps(next_cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    missing_archives = sorted(a for a, t in tasks.items() if not Path(t["zip_path"]).is_file())
    aggregate["errors"].extend({"archive": a, "error": "source ZIP not found under --game-root"} for a in missing_archives)
    elapsed = time.perf_counter() - started

    write_csv(out / "models_validation.csv", aggregate["models"],
              ["path","status","size_bytes","geometry_count","mesh_count","source_count","primitive_count",
               "polygon_count","triangle_count","vertex_count","bad_index_count","degenerate_triangle_count",
               "nonfinite_position_count","self_intersect_polygon_count","degenerate_triangle_details_truncated","error","note","warnings"])
    write_csv(out / "model_geometry_warnings.csv", aggregate["geometry_warnings"],
              ["archive","path","geometry_id","primitive_kind","primitive_index","triangle_index",
               "vertex_indices","vertex_a","vertex_b","vertex_c","cross_norm_sq","max_edge_length",
               "relative_area_ratio","classification"])
    shape_paths = set(aggregate["shape_paths"])
    managed_json_scopes = set(aggregate["managed_item_json_scopes"])
    managed_by_scope: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in aggregate["managed_items"]:
        scope = item.get("level_scope", "")
        if item.get("format") == "legacy_cs" and scope in managed_json_scopes:
            continue  # BeamNG prefers managedItemData.json when present.
        if item.get("status") in {"parsed", "parsed_with_class_case_warning"} and item.get("internal_name"):
            managed_by_scope[(scope, item["internal_name"].casefold())].append(item)

    forest_type_rows = []
    type_status_by_file: dict[str, Counter[str]] = defaultdict(Counter)
    for ref_row in aggregate["forest_types"]:
        matches = managed_item_matches(managed_by_scope, ref_row.get("level_scope", ""), ref_row["type"])
        row = dict(ref_row)
        if not matches:
            candidates = managed_item_name_candidates(
                aggregate["managed_items"], ref_row.get("level_scope", ""), ref_row["type"]
            )
            candidate_items = [candidate["definition"] for candidate in candidates]
            candidate_paths = sorted({item.get("path", "") for item in candidate_items if item.get("path")})
            candidate_methods = sorted({candidate["matched_by"] for candidate in candidates})
            row.update(status="unresolved_type", managed_definition_path="", shape_file="", shape_status="not_checked",
                       resolved_shape_path="", candidate_definition_path=";".join(candidate_paths),
                       candidate_match_method=";".join(candidate_methods), candidate_internal_name="",
                       candidate_shape_file="", candidate_shape_status="not_checked",
                       error="no_matching_internalName_in_level_managedItemData")
            if len(candidate_items) == 1:
                candidate = candidate_items[0]
                candidate_shape = candidate.get("shape_file", "")
                candidate_shape_path = shape_path_match(candidate_shape, row.get("level_scope", ""), shape_paths) if candidate_shape else None
                row.update(candidate_internal_name=candidate.get("internal_name", ""),
                           candidate_shape_file=candidate_shape,
                           candidate_shape_status=("found_in_scanned_archives" if candidate_shape_path
                                                    else "not_found_in_scanned_archives" if candidate_shape
                                                    else "missing"))
                row["error"] += ";json_key_or_name_candidate_only_not_valid_internalName_match"
            elif len(candidate_items) > 1:
                row["candidate_shape_status"] = "multiple_candidates_not_checked"
                row["error"] += ";multiple_json_key_or_name_candidates_not_valid_internalName_match"
        elif len(matches) > 1:
            row.update(status="ambiguous_definition", managed_definition_path=";".join(sorted(x["path"] for x in matches)),
                       shape_file="", shape_status="not_checked", resolved_shape_path="", error="multiple_definitions_for_same_level_and_internalName")
        else:
            definition = matches[0]
            shape = definition.get("shape_file", "")
            row.update(managed_definition_path=definition["path"], shape_file=shape)
            if not shape:
                row.update(status="missing_shape_file", shape_status="missing", resolved_shape_path="", error="managed_definition_has_no_shapeFile")
            else:
                matched_shape = shape_path_match(shape, row.get("level_scope", ""), shape_paths)
                if matched_shape:
                    row.update(status="resolved", shape_status="found_in_scanned_archives",
                               resolved_shape_path=matched_shape, error="")
                else:
                    row.update(status="missing_shape_asset", shape_status="not_found_in_scanned_archives",
                               error="shapeFile_path_not_found_in_any_scanned_archive")
        forest_type_rows.append(row)
        type_status_by_file[row["forest_path"]][row["status"]] += 1

    for row in aggregate["definitions"]:
        statuses = type_status_by_file.get(row["path"], Counter())
        row["unresolved_type_count"] = statuses.get("unresolved_type", 0)
        row["ambiguous_type_count"] = statuses.get("ambiguous_definition", 0)
        row["missing_shape_count"] = statuses.get("missing_shape_file", 0) + statuses.get("missing_shape_asset", 0)
        if row.get("status") not in {"parse_error", "unreadable"}:
            if row.get("invalid_placement_lines", 0):
                row["status"] = "invalid_placements"
            elif row["unresolved_type_count"] or row["ambiguous_type_count"] or row["missing_shape_count"]:
                row["status"] = "reference_warnings"
            else:
                row["status"] = "verified"

    managed_rows = []
    for item in aggregate["managed_items"]:
        row = dict(item)
        shape = row.get("shape_file", "")
        matched_shape = shape_path_match(shape, row.get("level_scope", ""), shape_paths) if shape else None
        row["resolved_shape_path"] = matched_shape or ""
        row["shape_status"] = ("found_in_scanned_archives" if matched_shape
                               else "not_found_in_scanned_archives" if shape else "missing")
        managed_rows.append(row)

    write_csv(out / "forest_definitions_validation.csv", aggregate["definitions"],
              ["path","status","placement_count","valid_placements","invalid_placement_lines","unique_type_count",
               "unresolved_type_count","ambiguous_type_count","missing_shape_count","error"])
    write_csv(out / "forest_type_references_validation.csv", forest_type_rows,
              ["forest_path","level_scope","type","instance_count","status","managed_definition_path","shape_file",
               "resolved_shape_path","shape_status","candidate_definition_path","candidate_match_method",
               "candidate_internal_name","candidate_shape_file","candidate_shape_status","error"])
    write_csv(out / "managed_item_definitions_validation.csv", managed_rows,
              ["path","format","datablock_name","json_key","name","internal_name","class","shape_file",
               "resolved_shape_path","status","shape_status","error"])
    write_csv(out / "forest_placement_errors.csv", aggregate["forest_line_errors"],
              ["path","line","error","raw_excerpt"])
    write_csv(out / "materials_validation.csv", aggregate["materials"],
              ["path","status","reference_count","same_archive_refs","unresolved_refs","error"])
    write_csv(out / "textures_validation.csv", aggregate["textures"],
              ["path","status","size_bytes","width","height","format","error"])
    write_csv(out / "dependencies_validation.csv", aggregate["dependencies"],
              ["source","reference","same_archive"])
    write_csv(out / "validation_errors.csv", aggregate["errors"], ["archive","error"])

    model_status = Counter(r.get("status", "unknown") for r in aggregate["models"])
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "inventory_dir": str(inv), "game_root": str(args.game_root),
        "archives_queued": len(work), "archives_missing": len(missing_archives), "archives_reused_from_cache": reused, "archives_rechecked": len(pending),
        "workers": workers, "logical_cpus": os.cpu_count() or 1,
        "elapsed_seconds": round(elapsed, 2),
        "models_checked": len(aggregate["models"]), "model_status": dict(model_status),
        "forest_definitions_checked": len(aggregate["definitions"]),
        "forest_placements_checked": sum(r.get("placement_count", 0) for r in aggregate["definitions"]),
        "forest_placement_lines_invalid": sum(r.get("invalid_placement_lines", 0) for r in aggregate["definitions"]),
        "managed_item_definitions_checked": len(managed_rows),
        "forest_type_references_checked": len(forest_type_rows),
        "forest_type_references_unresolved": sum(1 for r in forest_type_rows if r["status"] == "unresolved_type"),
        "forest_type_references_with_name_candidates": sum(
            1 for r in forest_type_rows if r.get("candidate_definition_path")
        ),
        "forest_type_references_ambiguous": sum(1 for r in forest_type_rows if r["status"] == "ambiguous_definition"),
        "forest_shape_assets_missing": sum(1 for r in forest_type_rows if r["status"] in {"missing_shape_file", "missing_shape_asset"}),
        "forest_definition_files_with_parse_errors": sum(1 for r in aggregate["definitions"] if r.get("status") in {"parse_error", "unreadable"}),
        "forest_files_with_reference_warnings": sum(1 for r in aggregate["definitions"] if r.get("status") == "reference_warnings"),
        "managed_item_definitions_invalid": sum(1 for r in aggregate["managed_items"] if r.get("status") not in {"parsed", "parsed_with_class_case_warning"}),
        "managed_item_class_case_warnings": sum(1 for r in aggregate["managed_items"] if r.get("status") == "parsed_with_class_case_warning"),
        "materials_checked": len(aggregate["materials"]),
        "textures_checked": len(aggregate["textures"]),
        "dependency_references": len(aggregate["dependencies"]),
        "errors": len(aggregate["errors"]),
        "limitations": [
            "DAE XML geometry/index validation is static analysis, not a full renderer or visual check.",
            "CDAE is only parsed if its payload is directly XML or gzip/zlib-compressed XML; otherwise it is explicitly marked opaque.",
            "Forest type resolution is scoped to the level and searches exact normalized DAE/CDAE paths across scanned archives.",
            "Cross-archive VFS overlays, archive priority, and .link target semantics are not fully emulated.",
            "No in-game material, LOD, pivot, scale, collision, or runtime performance claim is made."
        ]
    }
    (out / "validation_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nVALIDATION COMPLETE")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"Reports: {out}")
    return 0 if not aggregate["errors"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
