#!/usr/bin/env python3
# BeamNG Vegetation Asset Scanner
# Fast ZIP inventory + metadata dependency graph. Standard library only.
# Does NOT extract or modify game files.

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path, PurePosixPath

DEFAULT_GAME_ROOT = Path(r"E:\SteamLibrary\steamapps\common\BeamNG.drive")
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "BeamNG_Vegetation_Asset_DB"

# Extensions are deliberately separated: model geometry is indexed, never read.
MODEL_EXTS = {".dae", ".cdae"}
TEXTURE_EXTS = {".dds", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".tga", ".bmp"}
MATERIAL_EXTS = {".materials", ".material", ".mtl"}
DEFINITION_EXTS = {".forest4", ".forest", ".prefab"}
SIDECAR_SUFFIXES = (".dae.asset.json", ".cdae.asset.json")

# Metadata files eligible for content inspection. .dae is intentionally absent.
TEXT_EXTS = {
    ".json", ".materials", ".material", ".mtl", ".cs", ".forest4",
    ".forest", ".txt", ".lua", ".prefab", ".xml", ".ini"
}
MAX_METADATA_BYTES = 16 * 1024 * 1024
READ_CHUNK_LIMIT = 32 * 1024 * 1024

VEG_WORDS = re.compile(
    r"tree|trees|vegetation|forest|foliage|grass|bush|shrub|"
    r"pine|fir|spruce|juniper|larch|cedar|hemlock|birch|aspen|"
    r"alder|willow|maple|oak|beech|cypress|tundra|moss|fern|vine|"
    r"plant|leaf|leaves|branch|branches|woodland|underbrush|"
    r"sapling|stump|log|reed| cattail",
    re.IGNORECASE,
)
WINTER_WORDS = re.compile(
    r"snow|snowy|winter|frost|frozen|ice|alpine|mountain|cascades|"
    r"north|tundra|taiga|cold|arctic",
    re.IGNORECASE,
)
# Captures common asset references in JSON/XML/TS/Lua/BeamNG material files.
REF_RE = re.compile(
    r"""(?ix)
    ["']?
    (?P<path>
      (?:[A-Za-z0-9_$ .()+@~-]+[\\/])*
      [A-Za-z0-9_$ .()+@~-]+\.
      (?:dae|cdae|dds|png|jpe?g|tiff?|tga|bmp|json|cs|materials?|forest4?|prefab)
    )
    ["']?
    """
)
DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:/")
SCHEME_RE = re.compile(r"^(?:https?|file|data):", re.I)


def norm_path(value: str) -> str:
    value = value.replace("\\", "/").strip().strip('"').strip("'")
    while value.startswith("./"):
        value = value[2:]
    value = re.sub(r"/+", "/", value)
    return value


def classify(path: str, ext: str) -> tuple[str, bool, bool]:
    low = path.lower()
    veg = bool(VEG_WORDS.search(low))
    winter = bool(WINTER_WORDS.search(low))
    if ext in MODEL_EXTS:
        kind = "model"
    elif ext in TEXTURE_EXTS:
        kind = "texture"
    elif low.endswith(SIDECAR_SUFFIXES):
        kind = "model_sidecar"
    elif ext in MATERIAL_EXTS or low.endswith(".materials.json") or ".materials." in low:
        kind = "material"
    elif ext in DEFINITION_EXTS or (ext == ".json" and ("/forest/" in low or low.startswith("forest/"))):
        kind = "forest_definition"
    elif ext == ".json":
        kind = "json_metadata"
    elif ext in TEXT_EXTS:
        kind = "text_metadata"
    else:
        kind = "other"
    return kind, veg, winter


def looks_like_metadata(path: str, ext: str, size: int) -> bool:
    if ext not in TEXT_EXTS or size > MAX_METADATA_BYTES:
        return False
    low = path.lower()
    # Read relevant metadata, plus material/forest/sidecar files even with generic names.
    return bool(
        VEG_WORDS.search(low)
        or "material" in low
        or "forest" in low
        or low.endswith(SIDECAR_SUFFIXES)
        or "vegetation" in low
    )


def parse_metadata_bytes(data: bytes, source_path: str, archive: str):
    text = data.decode("utf-8-sig", errors="ignore")
    # Keep metadata text out of the database; store references only.
    for match in REF_RE.finditer(text):
        raw_ref = match.group("path")
        ref = norm_path(raw_ref)
        if not ref or SCHEME_RE.match(ref):
            continue
        ext = PurePosixPath(ref).suffix.lower()
        if ext not in MODEL_EXTS | TEXTURE_EXTS | MATERIAL_EXTS | {
            ".json", ".cs", ".forest4", ".forest", ".prefab"
        }:
            continue
        # Avoid treating obvious URLs and drive-letter paths as archive-relative paths.
        ref = ref.lstrip("/")
        yield {
            "source_archive": archive,
            "source_entry": source_path,
            "reference_raw": raw_ref,
            "reference_norm": ref,
            "reference_ext": ext,
            "reference_basename": PurePosixPath(ref).name.lower(),
        }


def worker_scan_zip(args):
    """Worker writes one JSONL spool, keeping IPC payloads small."""
    zip_path, game_root, spool_dir, winter_regex = args
    zip_path = Path(zip_path)
    game_root = Path(game_root)
    rel_archive = zip_path.relative_to(game_root).as_posix()
    archive_name = zip_path.name
    winter_name = bool(WINTER_WORDS.search(rel_archive))
    if winter_regex:
        winter_name = winter_name or bool(re.search(winter_regex, rel_archive, re.I))

    spool = Path(spool_dir) / (hashlib.sha1(rel_archive.encode("utf-8")).hexdigest() + ".jsonl")
    entry_count = 0
    metadata_count = 0
    veg_count = 0
    model_count = 0
    texture_count = 0
    total_uncompressed = 0
    errors = []

    try:
        with zipfile.ZipFile(zip_path, "r") as zf, spool.open("w", encoding="utf-8") as out:
            infos = zf.infolist()
            file_infos = [i for i in infos if not i.is_dir()]
            # Exact normalized path map is retained for resolving references in this archive.
            normalized = {}
            for info in file_infos:
                entry = norm_path(info.filename)
                normalized[entry.lower()] = info

            for info in file_infos:
                entry = norm_path(info.filename)
                ext = PurePosixPath(entry).suffix.lower()
                kind, veg_hit, winter_hit = classify(entry, ext)
                entry_count += 1
                total_uncompressed += info.file_size
                veg_count += int(veg_hit and kind != "other")
                model_count += int(ext in MODEL_EXTS)
                texture_count += int(ext in TEXTURE_EXTS)

                row = {
                    "type": "file",
                    "archive": rel_archive,
                    "entry": entry,
                    "extension": ext,
                    "kind": kind,
                    "size": info.file_size,
                    "compressed_size": info.compress_size,
                    "crc32": f"{info.CRC:08x}",
                    "is_vegetation_path": int(veg_hit),
                    "is_winter_path": int(winter_hit or winter_name),
                }
                out.write(json.dumps(row, ensure_ascii=False) + "\n")

            # Read only selected metadata, never model geometry or textures.
            for info in file_infos:
                entry = norm_path(info.filename)
                ext = PurePosixPath(entry).suffix.lower()
                if not looks_like_metadata(entry, ext, info.file_size):
                    continue
                try:
                    if info.file_size > READ_CHUNK_LIMIT:
                        continue
                    data = zf.read(info)
                    metadata_count += 1
                    for ref_row in parse_metadata_bytes(data, entry, rel_archive):
                        ref_row["type"] = "reference"
                        # Mark whether a same-archive exact target exists.
                        target = normalized.get(ref_row["reference_norm"].lower())
                        ref_row["same_archive_target"] = target.filename if target else ""
                        out.write(json.dumps(ref_row, ensure_ascii=False) + "\n")
                except Exception as exc:
                    errors.append(f"{entry}: {type(exc).__name__}: {exc}")

        return {
            "archive": rel_archive,
            "status": "OK",
            "entry_count": entry_count,
            "size_bytes": zip_path.stat().st_size,
            "uncompressed_bytes": total_uncompressed,
            "metadata_read_count": metadata_count,
            "vegetation_path_count": veg_count,
            "model_count": model_count,
            "texture_count": texture_count,
            "winter_name_match": int(winter_name),
            "spool": str(spool),
            "errors": errors,
        }
    except Exception as exc:
        try:
            spool.unlink(missing_ok=True)
        except Exception:
            pass
        return {
            "archive": rel_archive,
            "status": "ERROR",
            "entry_count": 0,
            "size_bytes": zip_path.stat().st_size if zip_path.exists() else 0,
            "uncompressed_bytes": 0,
            "metadata_read_count": 0,
            "vegetation_path_count": 0,
            "model_count": 0,
            "texture_count": 0,
            "winter_name_match": int(winter_name),
            "spool": "",
            "errors": [f"{type(exc).__name__}: {exc}"],
        }


SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS archives (
 archive TEXT PRIMARY KEY, status TEXT, entry_count INTEGER, size_bytes INTEGER,
 uncompressed_bytes INTEGER, metadata_read_count INTEGER, vegetation_path_count INTEGER,
 model_count INTEGER, texture_count INTEGER, winter_name_match INTEGER, scanned_at TEXT
);
CREATE TABLE IF NOT EXISTS files (
 id INTEGER PRIMARY KEY,
 archive TEXT NOT NULL, entry TEXT NOT NULL, extension TEXT, kind TEXT,
 size INTEGER, compressed_size INTEGER, crc32 TEXT,
 is_vegetation_path INTEGER, is_winter_path INTEGER,
 UNIQUE(archive, entry)
);
CREATE INDEX IF NOT EXISTS idx_files_kind ON files(kind);
CREATE INDEX IF NOT EXISTS idx_files_ext ON files(extension);
CREATE INDEX IF NOT EXISTS idx_files_veg ON files(is_vegetation_path);
CREATE INDEX IF NOT EXISTS idx_files_name ON files(entry);
CREATE TABLE IF NOT EXISTS references_found (
 id INTEGER PRIMARY KEY,
 source_archive TEXT, source_entry TEXT, reference_raw TEXT,
 reference_norm TEXT, reference_ext TEXT, reference_basename TEXT,
 same_archive_target TEXT
);
CREATE INDEX IF NOT EXISTS idx_refs_norm ON references_found(reference_norm);
CREATE INDEX IF NOT EXISTS idx_refs_base ON references_found(reference_basename);
CREATE TABLE IF NOT EXISTS loose_files (
 path TEXT PRIMARY KEY, extension TEXT, kind TEXT, size INTEGER,
 is_vegetation_path INTEGER, is_winter_path INTEGER
);
CREATE TABLE IF NOT EXISTS scan_errors (
 id INTEGER PRIMARY KEY, archive TEXT, entry TEXT, error TEXT
);
"""


def insert_spool(conn: sqlite3.Connection, spool_path: str):
    files, refs = [], []
    with open(spool_path, "r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["type"] == "file":
                files.append((
                    row["archive"], row["entry"], row["extension"], row["kind"],
                    row["size"], row["compressed_size"], row["crc32"],
                    row["is_vegetation_path"], row["is_winter_path"]
                ))
            else:
                refs.append((
                    row["source_archive"], row["source_entry"], row["reference_raw"],
                    row["reference_norm"], row["reference_ext"], row["reference_basename"],
                    row["same_archive_target"]
                ))
    with conn:
        conn.executemany("""
            INSERT OR REPLACE INTO files
            (archive,entry,extension,kind,size,compressed_size,crc32,is_vegetation_path,is_winter_path)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, files)
        conn.executemany("""
            INSERT INTO references_found
            (source_archive,source_entry,reference_raw,reference_norm,reference_ext,reference_basename,same_archive_target)
            VALUES (?,?,?,?,?,?,?)
        """, refs)


def scan_loose_files(conn, content_root: Path, excluded_zips: set[str]):
    count = 0
    for root, dirs, files in os.walk(content_root):
        dirs[:] = [d for d in dirs if d.lower() not in {"cache", "temp", "__pycache__"}]
        for name in files:
            path = Path(root) / name
            if path.suffix.lower() == ".zip":
                continue
            try:
                rel = path.relative_to(content_root.parent).as_posix()
                size = path.stat().st_size
                ext = path.suffix.lower()
                kind, veg, winter = classify(rel, ext)
                conn.execute("""
                    INSERT OR REPLACE INTO loose_files
                    (path,extension,kind,size,is_vegetation_path,is_winter_path)
                    VALUES (?,?,?,?,?,?)
                """, (rel, ext, kind, size, int(veg), int(winter)))
                count += 1
            except (OSError, PermissionError):
                continue
            if count % 5000 == 0:
                conn.commit()
    conn.commit()
    return count


def export_query(conn, filename, query, headers):
    path = OUT_DIR / filename
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(conn.execute(query))
    return path


def export_outputs(conn, out_dir: Path, summary: dict):
    global OUT_DIR
    OUT_DIR = out_dir
    exports = [
        ("archives.csv",
         "SELECT archive,status,entry_count,size_bytes,uncompressed_bytes,metadata_read_count,vegetation_path_count,model_count,texture_count,winter_name_match FROM archives ORDER BY archive",
         ["Archive","Status","EntryCount","ZipSizeBytes","UncompressedBytes","MetadataRead","VegetationPathHits","Models","Textures","WinterNameMatch"]),
        ("all_files.csv",
         "SELECT archive,entry,extension,kind,size,compressed_size,crc32,is_vegetation_path,is_winter_path FROM files ORDER BY archive,entry",
         ["Archive","Entry","Extension","Kind","SizeBytes","CompressedBytes","CRC32","VegetationPathHit","WinterPathHit"]),
        ("models.csv",
         "SELECT archive,entry,size,compressed_size,crc32,is_vegetation_path,is_winter_path FROM files WHERE kind='model' ORDER BY archive,entry",
         ["Archive","ModelPath","SizeBytes","CompressedBytes","CRC32","VegetationPathHit","WinterPathHit"]),
        ("vegetation_assets.csv",
         "SELECT archive,entry,extension,kind,size,compressed_size,crc32,is_vegetation_path,is_winter_path FROM files WHERE is_vegetation_path=1 AND kind IN ('model','model_sidecar','texture','material','forest_definition') ORDER BY kind,archive,entry",
         ["Archive","AssetPath","Extension","Kind","SizeBytes","CompressedBytes","CRC32","VegetationPathHit","WinterPathHit"]),
        ("vegetation_models.csv",
         "SELECT archive,entry,size,compressed_size,crc32,is_vegetation_path,is_winter_path FROM files WHERE kind='model' AND is_vegetation_path=1 ORDER BY archive,entry",
         ["Archive","ModelPath","SizeBytes","CompressedBytes","CRC32","VegetationPathHit","WinterPathHit"]),
        ("textures.csv",
         "SELECT archive,entry,size,compressed_size,crc32,is_vegetation_path,is_winter_path FROM files WHERE kind='texture' ORDER BY archive,entry",
         ["Archive","TexturePath","SizeBytes","CompressedBytes","CRC32","VegetationPathHit","WinterPathHit"]),
        ("materials.csv",
         "SELECT archive,entry,size,is_vegetation_path,is_winter_path FROM files WHERE kind='material' ORDER BY archive,entry",
         ["Archive","MaterialPath","SizeBytes","VegetationPathHit","WinterPathHit"]),
        ("forest_definitions.csv",
         "SELECT archive,entry,size,is_vegetation_path,is_winter_path FROM files WHERE kind='forest_definition' ORDER BY archive,entry",
         ["Archive","DefinitionPath","SizeBytes","VegetationPathHit","WinterPathHit"]),
        ("metadata_references.csv",
         "SELECT source_archive,source_entry,reference_raw,reference_norm,reference_ext,same_archive_target FROM references_found ORDER BY source_archive,source_entry",
         ["SourceArchive","SourceEntry","ReferenceRaw","ReferenceNormalized","ReferenceExtension","SameArchiveTarget"]),
        ("loose_files.csv",
         "SELECT path,extension,kind,size,is_vegetation_path,is_winter_path FROM loose_files ORDER BY path",
         ["Path","Extension","Kind","SizeBytes","VegetationPathHit","WinterPathHit"]),
        ("scan_errors.csv",
         "SELECT archive,entry,error FROM scan_errors ORDER BY archive,entry",
         ["Archive","Entry","Error"]),
    ]
    for args in exports:
        export_query(conn, *args)

    # A dependency view resolves exact archive paths first, then basename candidates.
    dep_path = out_dir / "dependency_candidates.csv"
    with dep_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["SourceArchive","SourceEntry","Reference","Extension","Resolution","CandidateArchive","CandidateEntry"])
        refs = conn.execute("""
            SELECT source_archive,source_entry,reference_norm,reference_ext,same_archive_target,reference_basename
            FROM references_found
        """)
        for source_archive, source_entry, ref, ext, same, base in refs:
            if same:
                w.writerow([source_archive,source_entry,ref,ext,"EXACT_SAME_ARCHIVE",source_archive,same])
                continue
            candidates = conn.execute("""
                SELECT archive,entry FROM files
                WHERE lower(entry)=lower(?) OR lower(entry) LIKE ?
                LIMIT 30
            """, (ref, "%/" + base)).fetchall()
            if candidates:
                for ca, ce in candidates:
                    w.writerow([source_archive,source_entry,ref,ext,"BASENAME_CANDIDATE",ca,ce])
            else:
                w.writerow([source_archive,source_entry,ref,ext,"UNRESOLVED","",""])

    return [out_dir / x[0] for x in exports] + [dep_path]


def main():
    parser = argparse.ArgumentParser(description="Fast BeamNG vegetation asset inventory scanner")
    parser.add_argument("--game-root", default=str(DEFAULT_GAME_ROOT), help="BeamNG.drive installation folder")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Output base folder")
    parser.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 1)))
    parser.add_argument("--winter-archive", default="", help="Optional regex to identify the winter map archive")
    parser.add_argument("--resume", action="store_true", help="Resume into the newest output folder with an existing inventory.db")
    parser.add_argument("--no-loose", action="store_true", help="Skip loose (non-ZIP) files under content")
    args = parser.parse_args()

    game_root = Path(args.game_root).expanduser().resolve()
    content_root = game_root / "content"
    output_base = Path(args.output).expanduser().resolve()
    if not content_root.is_dir():
        print(f"ERROR: BeamNG content directory not found: {content_root}", flush=True)
        return 2

    if args.resume:
        candidates = sorted(output_base.glob("*/inventory.db"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not candidates:
            print("ERROR: no previous inventory.db found to resume.", flush=True)
            return 2
        out_dir = candidates[0].parent
    else:
        out_dir = output_base / datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir.mkdir(parents=True, exist_ok=False)

    spool_dir = out_dir / "_spool"
    spool_dir.mkdir(exist_ok=True)
    db_path = out_dir / "inventory.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)

    zip_paths = sorted(content_root.rglob("*.zip"))
    # Resume skips archives already recorded as successful.
    done = {r[0] for r in conn.execute("SELECT archive FROM archives WHERE status='OK'")}
    pending = [p for p in zip_paths if p.relative_to(game_root).as_posix() not in done]

    print("=" * 72, flush=True)
    print("BEAMNG VEGETATION ASSET SCANNER", flush=True)
    print(f"Game: {game_root}", flush=True)
    print(f"ZIP archives: {len(zip_paths)} | Already indexed: {len(done)} | Pending: {len(pending)}", flush=True)
    print(f"Workers: {max(1,args.workers)} | Output: {out_dir}", flush=True)
    print("ZIPs are indexed without extraction; .dae geometry is never read.", flush=True)
    print("=" * 72, flush=True)

    started = time.time()
    completed = 0
    total = len(pending)
    worker_args = [(str(p), str(game_root), str(spool_dir), args.winter_archive) for p in pending]

    try:
        if worker_args:
            with ProcessPoolExecutor(max_workers=max(1, args.workers)) as pool:
                futures = {pool.submit(worker_scan_zip, a): a[0] for a in worker_args}
                for future in as_completed(futures):
                    result = future.result()
                    completed += 1
                    archive = result["archive"]
                    spool = result["spool"]
                    if spool and Path(spool).exists():
                        insert_spool(conn, spool)
                        Path(spool).unlink(missing_ok=True)
                    with conn:
                        conn.execute("""
                            INSERT OR REPLACE INTO archives
                            (archive,status,entry_count,size_bytes,uncompressed_bytes,metadata_read_count,
                             vegetation_path_count,model_count,texture_count,winter_name_match,scanned_at)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?)
                        """, (
                            result["archive"], result["status"], result["entry_count"], result["size_bytes"],
                            result["uncompressed_bytes"], result["metadata_read_count"],
                            result["vegetation_path_count"], result["model_count"], result["texture_count"],
                            result["winter_name_match"], datetime.now().astimezone().isoformat()
                        ))
                        for err in result["errors"]:
                            conn.execute("INSERT INTO scan_errors(archive,entry,error) VALUES (?,?,?)",
                                         (archive, "", err))
                    elapsed = time.time() - started
                    rate = completed / elapsed if elapsed else 0
                    eta = (total - completed) / rate if rate else 0
                    print(
                        f"[{len(done)+completed}/{len(zip_paths)}] {result['status']} "
                        f"{Path(archive).name} | entries={result['entry_count']:,} "
                        f"models={result['model_count']:,} textures={result['texture_count']:,} "
                        f"metadata={result['metadata_read_count']:,} | "
                        f"{elapsed:.1f}s elapsed, ETA {eta:.1f}s",
                        flush=True
                    )
                    conn.commit()
    except KeyboardInterrupt:
        print("\nInterrupted. Completed archives are saved; resume with --resume.", flush=True)
        conn.commit()
        conn.close()
        return 130

    loose_count = 0
    if not args.no_loose:
        print("Indexing loose files under content/ ...", flush=True)
        loose_count = scan_loose_files(conn, content_root, set())

    print("Building CSV exports and dependency candidates ...", flush=True)
    summary = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "game_root": str(game_root),
        "zip_count": len(zip_paths),
        "indexed_archives": conn.execute("SELECT COUNT(*) FROM archives WHERE status='OK'").fetchone()[0],
        "failed_archives": conn.execute("SELECT COUNT(*) FROM archives WHERE status<>'OK'").fetchone()[0],
        "zip_file_entries": conn.execute("SELECT COUNT(*) FROM files").fetchone()[0],
        "model_count": conn.execute("SELECT COUNT(*) FROM files WHERE kind='model'").fetchone()[0],
        "vegetation_model_candidates": conn.execute("SELECT COUNT(*) FROM files WHERE kind='model' AND is_vegetation_path=1").fetchone()[0],
        "texture_count": conn.execute("SELECT COUNT(*) FROM files WHERE kind='texture'").fetchone()[0],
        "vegetation_texture_candidates": conn.execute("SELECT COUNT(*) FROM files WHERE kind='texture' AND is_vegetation_path=1").fetchone()[0],
        "material_count": conn.execute("SELECT COUNT(*) FROM files WHERE kind='material'").fetchone()[0],
        "vegetation_material_candidates": conn.execute("SELECT COUNT(*) FROM files WHERE kind='material' AND is_vegetation_path=1").fetchone()[0],
        "forest_definition_count": conn.execute("SELECT COUNT(*) FROM files WHERE kind='forest_definition'").fetchone()[0],
        "vegetation_asset_candidates": conn.execute("SELECT COUNT(*) FROM files WHERE is_vegetation_path=1 AND kind IN ('model','model_sidecar','texture','material','forest_definition')").fetchone()[0],
        "metadata_reference_count": conn.execute("SELECT COUNT(*) FROM references_found").fetchone()[0],
        "loose_file_count": loose_count,
        "error_count": conn.execute("SELECT COUNT(*) FROM scan_errors").fetchone()[0],
        "winter_archive_regex": args.winter_archive or None,
        "notes": [
            "No archive contents are extracted to disk.",
            ".dae/.cdae geometry is indexed by path and size but never decompressed/read.",
            "Vegetation CSVs are path/name-based candidates; inspect them before treating every entry as a plant asset.",
            "Metadata references are heuristic candidates, not guaranteed runtime dependencies.",
            "Cross-archive basename matches are candidates and require validation before packaging.",
            "This database is an inventory foundation; it does not yet rewrite materials or spawn vegetation."
        ]
    }
    (out_dir / "inventory_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    export_outputs(conn, out_dir, summary)
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()

    print("\nSCAN COMPLETE", flush=True)
    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
    print(f"Results: {out_dir}", flush=True)
    print("Start by reviewing models.csv, forest_definitions.csv, metadata_references.csv and dependency_candidates.csv.", flush=True)
    print("SQLite master database: inventory.db", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
