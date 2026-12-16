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
        "degenerate_triangle_count": 0, "nonfinite_position_count": 0,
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

        def check_triangle(src: str | None, tri: tuple[int, int, int]):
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
            if sum(v*v for v in cross) <= 1e-24:
                result["degenerate_triangle_count"] += 1

        for prim in (e for e in mesh if local_name(e.tag) in {"triangles", "polylist", "polygons", "trifans", "tristrips"}):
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
            for flat in raw_polys:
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
                        check_triangle(src, (indices[i], indices[i+1], indices[i+2]))
                elif kind == "trifans":
                    for i in range(1, n-1):
                        check_triangle(src, (indices[0], indices[i], indices[i+1]))
                elif kind == "tristrips":
                    for i in range(n-2):
                        tri = (indices[i], indices[i+1], indices[i+2]) if i % 2 == 0 else (indices[i+1], indices[i], indices[i+2])
                        check_triangle(src, tri)
                else:
                    for i in range(1, n-1):
                        check_triangle(src, (indices[0], indices[i], indices[i+1]))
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

def inspect_archive(task: dict[str, Any]) -> dict[str, Any]:
    archive = task["archive"]
    path = task["zip_path"]
    results = {"archive": archive, "models": [], "definitions": [], "materials": [],
               "textures": [], "dependencies": [], "errors": []}
    try:
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            index = {norm(i.filename).lower(): i for i in infos if not i.is_dir()}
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
                            results["models"].append({"path": name, "size_bytes": len(data), "cdae_decoded": True, **checked})
                            continue
                    results["models"].append({"path": name, "status": status, "note": detail})

            for name in task["definitions"]:
                data, err = read_member(name, MAX_TEXT_BYTES)
                row = {"path": name}
                if err:
                    row.update(status="unreadable", error=err)
                else:
                    try:
                        obj = json.loads(data.decode("utf-8-sig"))
                        refs = []
                        def walk(v):
                            if isinstance(v, dict):
                                for vv in v.values(): walk(vv)
                            elif isinstance(v, list):
                                for vv in v: walk(vv)
                            elif isinstance(v, str):
                                refs.extend(text_references(v.encode("utf-8")))
                        walk(obj)
                        model_refs = sorted({r for r in refs if PurePosixPath(r).suffix.lower() in {".dae", ".cdae"}})
                        missing = [r for r in model_refs if r.lower() not in index]
                        row.update(status="parsed", reference_count=len(refs), model_reference_count=len(model_refs),
                                   same_archive_model_refs=len(model_refs)-len(missing), unresolved_model_refs=";".join(missing))
                    except Exception as exc:
                        row.update(status="parse_error", error=f"{type(exc).__name__}: {exc}")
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
                 "dependencies": [], "errors": []}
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
        return {"size": st.st_size, "mtime_ns": st.st_mtime_ns}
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

    missing_archives = sorted(set(tasks) - {t["archive"] for t in work})
    aggregate["errors"].extend({"archive": a, "error": "source ZIP not found under --game-root"} for a in missing_archives)
    elapsed = time.perf_counter() - started

    write_csv(out / "models_validation.csv", aggregate["models"],
              ["path","status","size_bytes","geometry_count","mesh_count","source_count","primitive_count",
               "polygon_count","triangle_count","vertex_count","bad_index_count","degenerate_triangle_count",
               "nonfinite_position_count","self_intersect_polygon_count","error","note","warnings"])
    write_csv(out / "forest_definitions_validation.csv", aggregate["definitions"],
              ["path","status","reference_count","model_reference_count","same_archive_model_refs","unresolved_model_refs","error"])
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
        "materials_checked": len(aggregate["materials"]),
        "textures_checked": len(aggregate["textures"]),
        "dependency_references": len(aggregate["dependencies"]),
        "errors": len(aggregate["errors"]),
        "limitations": [
            "DAE XML geometry/index validation is static analysis, not a full renderer or visual check.",
            "CDAE is only parsed if its payload is directly XML or gzip/zlib-compressed XML; otherwise it is explicitly marked opaque.",
            "Cross-archive VFS resolution and .link target semantics are not assumed from basename matches.",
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
