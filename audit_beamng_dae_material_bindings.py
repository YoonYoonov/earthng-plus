#!/usr/bin/env python3
"""Read-only COLLADA material-binding audit for BeamNG vegetation models.

Scans DAE files listed in a Phase 1 inventory, extracts COLLADA material
bindings, and compares their identifiers with BeamNG .materials.json catalogs.
It never extracts or modifies game archives. CDAE is intentionally skipped.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

DEFAULT_GAME_ROOT = Path(r"E:\SteamLibrary\steamapps\common\BeamNG.drive")
DEFAULT_DB_ROOT = Path(__file__).resolve().parent / "BeamNG_Vegetation_Asset_DB"
IMAGE_EXTS = {".dds", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".tga", ".bmp"}
TEXTURE_KEY_RE = re.compile(r"(?:map|texture|diffuse|normal|rough|metal|specular|color|detail|opacity|alpha|emissive)", re.I)


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def norm(value: str) -> str:
    value = value.replace("\\", "/").strip().strip('"').strip("'")
    while value.startswith("./"):
        value = value[2:]
    return re.sub(r"/+", "/", value).lstrip("/")


def read_inventory(path: Path, include_excluded: bool = False) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not include_excluded:
        rows = [r for r in rows if r.get("InventoryClass", "").lower() not in {
            "exclude_nonvegetation", "exclude_support_geometry", "exclude_lod"
        }]
    return rows


def parse_material_catalog(data: bytes, archive: str, entry: str) -> list[dict[str, Any]]:
    try:
        root = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return []
    found: list[dict[str, Any]] = []

    def walk(value: Any, key_hint: str = "") -> None:
        if isinstance(value, dict):
            name = value.get("name") or value.get("internalName") or ""
            map_to = value.get("mapTo") or value.get("mapto") or ""
            # Some BeamNG catalogs store material definitions as objects keyed by
            # material name instead of repeating that name in a "name" field.
            material_shape = any(k in value for k in (
                "class", "Stages", "stages", "mapTo", "mapto", "persistentId"
            ))
            if not name and not map_to and key_hint and material_shape:
                name = key_hint
            if name or map_to:
                textures: set[str] = set()
                def collect(node: Any, parent_key: str = "") -> None:
                    if isinstance(node, dict):
                        for k, v in node.items():
                            collect(v, str(k))
                    elif isinstance(node, list):
                        for item in node:
                            collect(item, parent_key)
                    elif isinstance(node, str):
                        if TEXTURE_KEY_RE.search(parent_key) or PurePosixPath(node).suffix.lower() in IMAGE_EXTS:
                            if PurePosixPath(node).suffix.lower() in IMAGE_EXTS or "/" in node or "\\" in node:
                                textures.add(norm(node))
                collect(value)
                found.append({
                    "archive": archive, "catalog": entry,
                    "name": str(name), "map_to": str(map_to),
                    "class": str(value.get("class", "")),
                    "textures": sorted(textures),
                })
            for k, v in value.items():
                walk(v, str(k))
        elif isinstance(value, list):
            for item in value:
                walk(item, key_hint)

    walk(root)
    # De-duplicate records exposed through nested traversal.
    unique = {}
    for item in found:
        key = (item["archive"], item["catalog"], item["name"], item["map_to"])
        unique[key] = item
    return list(unique.values())


def parse_dae_bindings(data: bytes, model_archive: str, model_path: str) -> tuple[list[dict[str, str]], str]:
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        return [], f"xml_parse_error: {exc}"

    material_effects: dict[str, str] = {}
    for material in (e for e in root.iter() if local(e.tag) == "material"):
        mid = material.attrib.get("id", "")
        effect = next((e.attrib.get("url", "").lstrip("#")
                       for e in material.iter() if local(e.tag) == "instance_effect"), "")
        if mid:
            material_effects[mid] = effect

    primitive_symbols = sorted({
        e.attrib.get("material", "")
        for e in root.iter()
        if local(e.tag) in {"triangles", "polylist", "polygons", "trifans", "tristrips"}
        and e.attrib.get("material")
    })

    rows: list[dict[str, str]] = []
    geometry_instances = [e for e in root.iter() if local(e.tag) in {"instance_geometry", "instance_controller"}]
    for instance in geometry_instances:
        geometry_id = instance.attrib.get("url", "").lstrip("#")
        for binding in (e for e in instance.iter() if local(e.tag) == "instance_material"):
            target = binding.attrib.get("target", "").lstrip("#")
            symbol = binding.attrib.get("symbol", "")
            rows.append({
                "model_archive": model_archive, "model_path": model_path,
                "geometry_target": geometry_id, "material_symbol": symbol,
                "material_target": target, "effect_target": material_effects.get(target, ""),
                "binding_source": "instance_material",
            })

    if not rows:
        # Keep primitive material symbols visible when a DAE omits visual-scene bindings.
        for symbol in primitive_symbols:
            rows.append({
                "model_archive": model_archive, "model_path": model_path,
                "geometry_target": "", "material_symbol": symbol,
                "material_target": "", "effect_target": "",
                "binding_source": "primitive_symbol_only",
            })
    if not rows:
        rows.append({
            "model_archive": model_archive, "model_path": model_path,
            "geometry_target": "", "material_symbol": "",
            "material_target": "", "effect_target": "",
            "binding_source": "no_material_binding_found",
        })
    return rows, "parsed"


def identifier_variants(value: str, kind: str) -> list[tuple[str, str]]:
    """Return conservative identifier forms, retaining the original identifier."""
    original = value.strip().lower()
    if not original:
        return []
    variants = [(original, "exact")]
    suffixes = (("-material", "_material", "-effect", "_effect")
                if kind in {"symbol", "target"}
                else ("-effect", "_effect", "-material", "_material"))
    current = original
    # COLLADA exports can stack suffixes (for example, "-material-material").
    # Generate progressively shorter forms, but never alter the source value.
    while True:
        suffix = next((item for item in suffixes
                       if current.endswith(item) and len(current) > len(item)), "")
        if not suffix:
            break
        current = current[:-len(suffix)]
        if all(existing[0] != current for existing in variants):
            variants.append((current, "suffix_normalized"))
    return variants


def match_catalogs(binding: dict[str, str], catalogs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Match exact identifiers first, then conservative COLLADA suffix variants."""
    lookup: dict[str, tuple[int, str]] = {}
    for field, kind in (("material_symbol", "symbol"),
                        ("material_target", "target"),
                        ("effect_target", "effect")):
        for key, method in identifier_variants(binding.get(field, ""), kind):
            rank = 0 if method == "exact" else 1
            if key not in lookup or rank < lookup[key][0]:
                lookup[key] = (rank, method)
    if not lookup:
        return []

    matches: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for material in catalogs:
        identifiers = {
            str(material.get("name", "")).strip().lower(),
            str(material.get("map_to", "")).strip().lower(),
        }
        identifiers.discard("")
        hits = [(key, method) for key, (_, method) in lookup.items() if key in identifiers]
        if not hits:
            continue
        method = "exact" if any(m == "exact" for _, m in hits) else "suffix_normalized"
        ident = (str(material.get("archive", "")), str(material.get("catalog", "")),
                 str(material.get("name", "")), str(material.get("map_to", "")))
        candidate = dict(material)
        candidate["_match_method"] = method
        matches[ident] = candidate
    exact_matches = [record for record in matches.values() if record["_match_method"] == "exact"]
    return exact_matches if exact_matches else list(matches.values())


def catalog_definition_signature(record: dict[str, Any]) -> tuple[str, str, str, tuple[str, ...]]:
    """Collapse identical definitions repeated in level archives, but retain real conflicts."""
    return (str(record.get("name", "")).strip().lower(),
            str(record.get("map_to", "")).strip().lower(),
            str(record.get("class", "")).strip().lower(),
            tuple(sorted(record.get("textures", []))))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run_audit(game_root: Path, inventory_dir: Path, output_dir: Path,
              include_excluded: bool = False, model_limit: int = 0) -> dict[str, Any]:
    inventory_path = inventory_dir / "vegetation_models_reviewed.csv"
    models = read_inventory(inventory_path, include_excluded)
    if model_limit > 0:
        models = models[:model_limit]

    catalog_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    catalog_count = 0
    catalog_errors = 0
    zip_cache: dict[Path, zipfile.ZipFile] = {}
    try:
        # Material catalogs are small metadata files; index them across all scanned content ZIPs.
        for archive_path in sorted((game_root / "content").rglob("*.zip")):
            try:
                zf = zipfile.ZipFile(archive_path, "r")
                zip_cache[archive_path] = zf
                for info in zf.infolist():
                    if info.is_dir() or not info.filename.lower().endswith((".materials.json", ".materials")):
                        continue
                    try:
                        records = parse_material_catalog(zf.read(info), archive_path.relative_to(game_root).as_posix(),
                                                         norm(info.filename))
                        for record in records:
                            for key in (record["name"], record["map_to"]):
                                if key:
                                    catalog_index[key.strip().lower()].append(record)
                        catalog_count += 1
                    except (OSError, RuntimeError, zipfile.BadZipFile):
                        catalog_errors += 1
            except (OSError, zipfile.BadZipFile):
                catalog_errors += 1

        binding_rows: list[dict[str, Any]] = []
        model_errors = 0
        parsed_models = 0
        for model in models:
            archive_rel = norm(model.get("Archive", ""))
            model_path = norm(model.get("ModelPath", ""))
            archive_path = game_root / archive_rel
            zf = zip_cache.get(archive_path)
            if zf is None:
                try:
                    zf = zipfile.ZipFile(archive_path, "r")
                    zip_cache[archive_path] = zf
                except (OSError, zipfile.BadZipFile):
                    model_errors += 1
                    continue
            try:
                data = zf.read(model_path)
            except (KeyError, OSError, RuntimeError, zipfile.BadZipFile):
                model_errors += 1
                continue
            bindings, parse_status = parse_dae_bindings(data, archive_rel, model_path)
            parsed_models += int(parse_status == "parsed")
            for binding in bindings:
                candidate_pool = []
                candidate_seen = set()
                for field, kind in (("material_symbol", "symbol"),
                                    ("material_target", "target"),
                                    ("effect_target", "effect")):
                    for key, _method in identifier_variants(binding.get(field, ""), kind):
                        for record in catalog_index.get(key, []):
                            ident = (record["archive"], record["catalog"], record["name"], record["map_to"])
                            if ident not in candidate_seen:
                                candidate_seen.add(ident)
                                candidate_pool.append(record)
                candidate_records = match_catalogs(binding, candidate_pool)
                signatures = {catalog_definition_signature(r) for r in candidate_records}
                status = ("unmatched" if not candidate_records else
                          "matched" if len(signatures) == 1 else "ambiguous")
                if not candidate_records:
                    candidate_records = [{}]
                for record in candidate_records:
                    binding_rows.append({
                        **binding,
                        "parse_status": parse_status,
                        "catalog_match_status": status,
                        "catalog_match_method": record.get("_match_method", ""),
                        "catalog_archive": record.get("archive", ""),
                        "catalog_path": record.get("catalog", ""),
                        "catalog_material_name": record.get("name", ""),
                        "catalog_map_to": record.get("map_to", ""),
                        "catalog_material_class": record.get("class", ""),
                        "texture_references": ";".join(record.get("textures", [])),
                    })

        output_dir.mkdir(parents=True, exist_ok=True)
        fields = [
            "model_archive", "model_path", "geometry_target", "material_symbol",
            "material_target", "effect_target", "binding_source", "parse_status",
            "catalog_match_status", "catalog_match_method", "catalog_archive", "catalog_path",
            "catalog_material_name", "catalog_map_to", "catalog_material_class",
            "texture_references",
        ]
        write_csv(output_dir / "dae_material_binding_audit.csv", binding_rows, fields)
        counts = defaultdict(int)
        for row in binding_rows:
            counts[row["catalog_match_status"]] += 1
        summary = {
            "inventory_dir": inventory_dir.name,
            "models_selected": len(models),
            "models_parsed": parsed_models,
            "model_read_errors": model_errors,
            "material_catalog_files_indexed": catalog_count,
            "material_catalog_read_errors": catalog_errors,
            "binding_rows": len(binding_rows),
            "binding_match_status_counts": dict(sorted(counts.items())),
            "cdae_note": "CDAE is not parsed; only DAE files listed in vegetation_models_reviewed.csv are processed.",
            "limitations": [
                "Material catalogs are parsed from array records and material-shaped objects keyed by material name.",
                "Matching tries exact case-insensitive identifiers first, then only terminal -material/_material or -effect/_effect suffix normalization; the original DAE identifiers are preserved.",
                "Repeated identical catalog definitions are treated as one logical match; conflicting definitions remain ambiguous.",
                "Unmatched may indicate an external/global material library, a catalog format not recognized by the parser, or a BeamNG-specific mapping not represented by supported identifiers.",
                "Catalog matches are metadata matches, not proof of runtime VFS resolution or successful rendering.",
                "Archive overlay precedence and loose files outside content ZIPs are not simulated.",
            ],
        }
        (output_dir / "dae_material_binding_audit_summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return summary
    finally:
        for zf in zip_cache.values():
            try:
                zf.close()
            except Exception:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-root", type=Path, default=DEFAULT_GAME_ROOT)
    parser.add_argument("--inventory-dir", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--include-excluded", action="store_true")
    parser.add_argument("--limit-models", type=int, default=0,
                        help="Process only the first N inventory rows (smoke test; not a complete audit).")
    args = parser.parse_args()
    inventory_dir = args.inventory_dir or latest_inventory(DEFAULT_DB_ROOT)
    output_dir = args.output_dir or inventory_dir / "dae_material_binding_audit"
    if not (args.game_root / "content").is_dir():
        parser.error(f"BeamNG content directory not found: {args.game_root / 'content'}")
    summary = run_audit(args.game_root, inventory_dir, output_dir,
                        args.include_excluded, args.limit_models)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def latest_inventory(root: Path) -> Path:
    candidates = sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True) if root.exists() else []
    for candidate in candidates:
        if (candidate / "vegetation_models_reviewed.csv").exists():
            return candidate
    raise FileNotFoundError(f"No reviewed inventory found under {root}")


if __name__ == "__main__":
    raise SystemExit(main())
