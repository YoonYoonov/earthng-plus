#!/usr/bin/env python3
# BeamNG vegetation inventory refresh
# Scans the installed game's ZIP archives without extracting them.
# Existing inventory files are NOT overwritten. Results go to a timestamped folder.

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

GAME_ROOT = Path(r"E:\SteamLibrary\steamapps\common\BeamNG.drive")
OUTPUT_BASE = Path(__file__).resolve().parent / "Vegetation_Inventory_Refresh"

# Broad enough to catch northern/coniferous vegetation, not just filenames containing "tree".
KEYWORDS = re.compile(
    r"tree|trees|vegetation|forest|foliage|grass|bush|shrub|"
    r"pine|fir|spruce|juniper|larch|cedar|hemlock|birch|aspen|"
    r"alder|willow|maple|oak|beech|cypress|tundra|moss|fern|vine",
    re.IGNORECASE,
)
TEXT_EXTS = {".json", ".dae", ".cs", ".materials", ".forest4", ".txt", ".lua", ".prefab"}
MODEL_EXTS = {".dae", ".cdae"}
TEXTURE_EXTS = {".dds", ".png", ".jpg", ".jpeg", ".tif", ".tga"}
VEGETATION_EXTS = MODEL_EXTS | TEXTURE_EXTS | {".json", ".cs", ".forest4"}
REFERENCE_RE = re.compile(
    r"(?P<path>(?:[A-Za-z0-9_ .()+-]+/)+[A-Za-z0-9_ .()+-]+[.]"
    r"(?:dae|cdae|dds|png|jpg|jpeg|tif|tga|json|cs|forest4))",
    re.IGNORECASE,
)

def csv_write(path: Path, rows, fields):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def main():
    if not GAME_ROOT.exists():
        print(f"ERROR: Game folder not found: {GAME_ROOT}")
        print("Edit GAME_ROOT near the top of this script and run again.")
        return 2

    content_root = GAME_ROOT / "content"
    if not content_root.exists():
        print(f"ERROR: content folder not found: {content_root}")
        return 2

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = OUTPUT_BASE / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    zip_paths = sorted(content_root.rglob("*.zip"))
    archive_rows = []
    asset_rows = []
    winter_rows = []
    errors = []
    total_entries = 0

    print(f"Game: {GAME_ROOT}")
    print(f"ZIP archives found: {len(zip_paths)}")
    print("Scanning archives. Large maps may take a little while...\n")

    for number, zip_path in enumerate(zip_paths, 1):
        rel_archive = zip_path.relative_to(GAME_ROOT).as_posix()
        archive_name = zip_path.name
        is_winter_map = "snowy_mountain" in rel_archive.lower() or "north_cascades" in rel_archive.lower()
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                infos = [i for i in zf.infolist() if not i.is_dir()]
                total_entries += len(infos)
                archive_rows.append({
                    "Archive": rel_archive,
                    "Status": "OK",
                    "EntryCount": len(infos),
                    "SizeBytes": zip_path.stat().st_size,
                    "IsWinterMap": is_winter_map,
                })

                # Index all names first, so metadata references can be matched to real archive entries.
                normalized = {}
                for info in infos:
                    p = info.filename.replace("\\", "/").lstrip("./")
                    normalized[p.lower()] = info

                for info in infos:
                    entry = info.filename.replace("\\", "/")
                    ext = Path(entry).suffix.lower()
                    lower = entry.lower()
                    path_hit = bool(KEYWORDS.search(lower))
                    # The winter map gets its own complete file listing, not only keyword hits.
                    if is_winter_map:
                        winter_rows.append({
                            "Archive": rel_archive,
                            "Entry": entry,
                            "Extension": ext,
                            "SizeBytes": info.file_size,
                            "VegetationNameHit": path_hit,
                        })

                    if path_hit and ext in VEGETATION_EXTS:
                        asset_rows.append({
                            "Archive": rel_archive,
                            "Entry": entry,
                            "Extension": ext,
                            "SizeBytes": info.file_size,
                            "FoundBy": "Archive path/name match",
                        })

                # Read text metadata and collect explicit references to vegetation assets.
                # This catches assets whose own filename is generic but which are referenced by forest/material files.
                for info in infos:
                    entry = info.filename.replace("\\", "/")
                    ext = Path(entry).suffix.lower()
                    if ext not in TEXT_EXTS or info.file_size > 12 * 1024 * 1024:
                        continue
                    try:
                        raw = zf.read(info)
                        text = raw.decode("utf-8-sig", errors="ignore")
                        if not KEYWORDS.search(entry + " " + text[:200000]):
                            continue
                        for match in REFERENCE_RE.finditer(text):
                            ref = match.group("path").replace("\\", "/").lstrip("./")
                            ref_ext = Path(ref).suffix.lower()
                            if ref_ext not in VEGETATION_EXTS:
                                continue
                            # Resolve exact archive-local reference when possible.
                            target = normalized.get(ref.lower())
                            if target:
                                asset_rows.append({
                                    "Archive": rel_archive,
                                    "Entry": target.filename.replace("\\", "/"),
                                    "Extension": ref_ext,
                                    "SizeBytes": target.file_size,
                                    "FoundBy": f"Referenced by {entry}",
                                })
                            else:
                                # Keep unresolved references visible; they may point into another archive.
                                asset_rows.append({
                                    "Archive": rel_archive,
                                    "Entry": ref,
                                    "Extension": ref_ext,
                                    "SizeBytes": 0,
                                    "FoundBy": f"Referenced by {entry} (unresolved in same archive)",
                                })
                    except Exception as exc:
                        errors.append({
                            "Archive": rel_archive,
                            "Entry": entry,
                            "Error": f"Metadata read failed: {exc}",
                        })

        except Exception as exc:
            archive_rows.append({
                "Archive": rel_archive,
                "Status": "ERROR",
                "EntryCount": 0,
                "SizeBytes": zip_path.stat().st_size if zip_path.exists() else 0,
                "IsWinterMap": is_winter_map,
            })
            errors.append({"Archive": rel_archive, "Entry": "", "Error": str(exc)})

        if number % 10 == 0 or number == len(zip_paths):
            print(f"[{number}/{len(zip_paths)}] {archive_name}")

    # Deduplicate identical archive/entry/source combinations.
    dedup = {}
    for row in asset_rows:
        key = (row["Archive"], row["Entry"], row["FoundBy"])
        dedup[key] = row
    asset_rows = list(dedup.values())

    # Make a useful focused list of likely vegetation assets inside the new winter map.
    winter_veg = [
        r for r in winter_rows
        if r["Extension"] in VEGETATION_EXTS
        and (r["VegetationNameHit"] or r["Extension"] in MODEL_EXTS | TEXTURE_EXTS)
    ]

    csv_write(out_dir / "archives.csv", archive_rows,
              ["Archive", "Status", "EntryCount", "SizeBytes", "IsWinterMap"])
    csv_write(out_dir / "vegetation_assets.csv", asset_rows,
              ["Archive", "Entry", "Extension", "SizeBytes", "FoundBy"])
    csv_write(out_dir / "winter_map_all_files.csv", winter_rows,
              ["Archive", "Entry", "Extension", "SizeBytes", "VegetationNameHit"])
    csv_write(out_dir / "winter_map_vegetation_candidates.csv", winter_veg,
              ["Archive", "Entry", "Extension", "SizeBytes", "VegetationNameHit"])
    csv_write(out_dir / "scan_errors.csv", errors, ["Archive", "Entry", "Error"])

    summary = {
        "GeneratedAt": datetime.now().astimezone().isoformat(),
        "GameRoot": str(GAME_ROOT),
        "ArchiveCount": len(zip_paths),
        "ArchiveEntryCount": total_entries,
        "VegetationAssetRecordCount": len(asset_rows),
        "WinterMapFileCount": len(winter_rows),
        "WinterMapVegetationCandidateCount": len(winter_veg),
        "ErrorCount": len(errors),
        "WinterMapArchive": next((r["Archive"] for r in archive_rows if r["IsWinterMap"]), None),
        "Notes": [
            "This is a fresh scan of the installed game, not a merge into the old inventory.",
            "winter_map_all_files.csv contains every file listed in snowy_mountain.zip.",
            "vegetation_assets.csv contains path/name matches and references found in readable metadata.",
            "Unresolved references are retained with SizeBytes=0 for later investigation.",
            "The scanner indexes ZIP contents; it does not extract or modify game files."
        ],
    }
    (out_dir / "inventory_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\nSCAN COMPLETE")
    print(f"Archives: {len(zip_paths)}")
    print(f"All ZIP entries: {total_entries}")
    print(f"Vegetation records: {len(asset_rows)}")
    print(f"Winter map files: {len(winter_rows)}")
    print(f"Winter vegetation candidates: {len(winter_veg)}")
    print(f"Errors: {len(errors)}")
    print(f"Output: {out_dir}")
    print("\nIMPORTANT: Review winter_map_vegetation_candidates.csv first.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
