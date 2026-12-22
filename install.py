#!/usr/bin/env python3
"""Build and install EarthNG's planet ZIP into the local BeamNG user folder.

Run:
    python install.py
    python install.py --game-dir "D:/BeamNG/BeamNG.drive/current"
    python install.py --lang en

When the private developer assets needed for a full rebuild are absent, the
currently installed earthng_planet.zip is used as the baseline. Files from this
checkout's mod/ directory and generated level files are then overlaid into it.
This is the normal source-editing workflow for a player checkout.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "mod"
ZIP_NAME = "earthng_planet.zip"
EXCLUDED_PREFIXES = (
    "earthng/countries/",
    "earthng/planet/maps/",
    "earthng/planet/far/",
)
EXCLUDED_FILES = {"earthng/planet/guide.json"}
EXCLUDED_PREFIXES += ("ui/modules/apps/EarthNGSurfaceProbe/", "ui/modules/apps/EarthNGGrassDebug/", "ui/modules/apps/EarthNGBuildNumber/", "ui/modules/apps/EarthNGPerformanceMonitor/")
OBSOLETE_ARCHIVE_PATHS = ("EarthNGSunDebug/", "e2r_sun_debug.lua", "e2r/sun/debug.lua", "ui/modules/apps/EarthNGModInfo/")

EXPECTED_BUILD_ID = "0.016"
EXPECTED_GRASS_EVENT = "EarthNGGrassDebugUpdate"
EXPECTED_FOREST_GUARD = "Forest kind quarantined after 3 consecutive createNewItem failures"
EXPECTED_TREE_SCALE_POLICY = "Full-size tree eligibility is independent of render scale"
EXPECTED_TRUNK_RETRY = "Tree trunk collision queue retries transient Forest insertion failures"
EXPECTED_TRUNK_SHARDING = "Tree trunk collision queue is spatially sharded into nine local Forest kinds"
EXPECTED_ALL_TREES = "Every asset in a tree asset family is eligible for a trunk collider."
EXPECTED_TREE_COLLISION_DISABLED = "M.TREE_TRUNK_COLLISION_ENABLED = false"
RELEASE_INFO_PATH = "lua/ge/extensions/e2r/release_info.lua"
WORLD_LUA_PATH = "lua/ge/extensions/e2r/world.lua"
PERFORMANCE_MONITOR_PATH = "lua/ge/extensions/e2r/performance/monitor.lua"


def say(message: str) -> None:
    print(f"[EarthNG] {message}", flush=True)


def find_game_dir() -> Path | None:
    candidates: list[Path] = []
    explicit = os.environ.get("BEAMNG_USER_FOLDER")
    if explicit:
        candidates.append(Path(explicit).expanduser())
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.extend((
            Path(local) / "BeamNG" / "BeamNG.drive" / "current",
            Path(local) / "BeamNG.drive" / "current",
        ))
    for candidate in candidates:
        if (candidate / "mods").is_dir():
            return candidate
    return None


def ensure_dependencies() -> None:
    try:
        import PIL  # noqa: F401
    except ImportError:
        requirements = ROOT / "requirements-fast.txt"
        if not requirements.is_file():
            raise RuntimeError("requirements-fast.txt is missing.")
        say("Installing the builder's Python dependencies...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements)
        ])


def patch_installed_planet(base_zip: Path, output_zip: Path, lang: str) -> Path:
    """Overlay this checkout's mod/ files onto the installed official planet ZIP."""
    sys.path.insert(0, str(ROOT / "earthng"))
    import build_mod

    replacements: dict[str, bytes] = {}
    for source in (ROOT / "mod").rglob("*"):
        if not source.is_file():
            continue
        name = source.relative_to(ROOT / "mod").as_posix()
        if name.startswith(EXCLUDED_PREFIXES) or name in EXCLUDED_FILES:
            continue
        if name == build_mod.WORLD_LUA:
            text = source.read_text(encoding="utf-8")
            marker = "local LANG = 'uk'"
            if text.count(marker) != 1:
                raise RuntimeError(
                    f"{name}: expected exactly one {marker!r} language marker."
                )
            text = text.replace(marker, f"local LANG = '{lang}'")
            replacements[name] = text.encode("utf-8")
        else:
            replacements[name] = source.read_bytes()

    for name, data in build_mod.level_files(lang).items():
        replacements[name] = data if isinstance(data, bytes) else data.encode("utf-8")

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_zip.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(base_zip, "r") as source_zip:
            bad = source_zip.testzip()
            if bad is not None:
                raise RuntimeError(f"The installed planet archive is damaged: {bad}")
            entries = {
                item.filename: source_zip.read(item.filename)
                for item in source_zip.infolist()
                if not item.is_dir()
            }

        # Remove obsolete taxi files if the baseline came from the earlier taxi build.
        entries = {
            name: data for name, data in entries.items()
            if "taxi" not in name.lower()
            and "earthngtaxi" not in name.lower()
            and not any(token.lower() in name.lower() for token in OBSOLETE_ARCHIVE_PATHS)
        }
        entries.update(replacements)

        with zipfile.ZipFile(
            temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as target_zip:
            for name, data in entries.items():
                target_zip.writestr(name, data)

        with zipfile.ZipFile(temporary, "r") as check:
            bad = check.testzip()
            if bad:
                raise RuntimeError(f"Built archive failed validation at {bad}")
            names = set(check.namelist())
            required = (
                "lua/ge/extensions/e2r/world.lua",
                "lua/ge/extensions/e2r/performance/monitor.lua",
                "lua/ge/extensions/e2r/planetMap.lua",
            )
            missing = [name for name in required if name not in names]
            if missing:
                raise RuntimeError("Built ZIP is missing required files: " + ", ".join(missing))
        os.replace(temporary, output_zip)
    finally:
        if temporary.exists():
            temporary.unlink()
    return output_zip


def verify_archive_markers(archive_path: Path, stage: str) -> None:
    """Fail unless the exact dev markers and the tree collision asset are present in this ZIP."""
    with zipfile.ZipFile(archive_path, "r") as archive:
        try:
            release_info = archive.read(RELEASE_INFO_PATH).decode("utf-8")
            world_lua = archive.read(WORLD_LUA_PATH).decode("utf-8")
            monitor_lua = archive.read(PERFORMANCE_MONITOR_PATH).decode("utf-8")
            knock_lua = archive.read("lua/ge/extensions/e2r/knock.lua").decode("utf-8")
            tree_collider = archive.read("earthng/planet/collision/tree_trunk.dae")
        except KeyError as exc:
            raise RuntimeError(f"{stage}: archive is missing {exc.args[0]}") from exc
    try:
        collider_root = ET.fromstring(tree_collider)
    except ET.ParseError as exc:
        raise RuntimeError(f"{stage}: tree trunk collision DAE is invalid XML: {exc}") from exc
    collider_names = {node.attrib.get("name") for node in collider_root.iter()}
    if not {"collision-1", "ColCapsule-1", "trunk_detail2"}.issubset(collider_names):
        raise RuntimeError(f"{stage}: tree trunk DAE is missing collision-1, ColCapsule-1 or its positive detail level.")
    missing = []
    if EXPECTED_BUILD_ID not in release_info:
        missing.append(f"{RELEASE_INFO_PATH} does not contain {EXPECTED_BUILD_ID}")
    if EXPECTED_GRASS_EVENT not in world_lua:
        missing.append(f"{WORLD_LUA_PATH} does not contain {EXPECTED_GRASS_EVENT}")
    if EXPECTED_FOREST_GUARD not in world_lua:
        missing.append(f"{WORLD_LUA_PATH} does not contain per-kind Forest failure isolation")
    if EXPECTED_TREE_SCALE_POLICY not in knock_lua:
        missing.append("lua/ge/extensions/e2r/knock.lua does not contain the full-size tree scale policy")
    if EXPECTED_ALL_TREES not in knock_lua:
        missing.append("lua/ge/extensions/e2r/knock.lua does not include every tree asset family")
    if EXPECTED_TREE_COLLISION_DISABLED not in world_lua:
        missing.append("lua/ge/extensions/e2r/world.lua does not disable tree trunk colliders for the baseline")
    if EXPECTED_TRUNK_RETRY not in world_lua:
        missing.append("lua/ge/extensions/e2r/world.lua does not contain recoverable tree trunk queue retries")
    if EXPECTED_TRUNK_SHARDING not in world_lua:
        missing.append("lua/ge/extensions/e2r/world.lua does not contain spatially sharded tree trunk queues")
    if EXPECTED_BUILD_ID not in monitor_lua:
        missing.append(f"{PERFORMANCE_MONITOR_PATH} does not contain {EXPECTED_BUILD_ID}")
    if missing:
        raise RuntimeError(f"{stage}: DEV marker verification failed: " + "; ".join(missing))
    if "TreeTrunkDetail" not in tree_collider.decode("utf-8") or "TreeTrunkCapsule" not in tree_collider.decode("utf-8"):
        raise RuntimeError(f"{stage}: tree trunk DAE is missing its visual-detail or collision geometry.")
    say(f"{stage}: verified build {EXPECTED_BUILD_ID}, grass telemetry, per-kind Forest isolation, recoverable, spatially sharded tree logic, disabled tree trunk colliders, Performance Monitor marker and DAE integrity.")

def inspect_basemap_images(archive_path: Path, stage: str) -> int:
    """Check the picker's content-addressed PNG tiles, without rejecting recoverable bad tiles."""
    from PIL import Image

    index_path = "earthng/planet/basemap/index.json"
    prefix = "earthng/planet/basemap/t/"
    with zipfile.ZipFile(archive_path, "r") as archive:
        try:
            index = json.loads(archive.read(index_path))
        except (KeyError, ValueError) as exc:
            say(f"{stage}: WARNING: basemap index is unavailable or invalid ({exc}).")
            return 1
        tile_names = set(index.get("tiles", {}).values())
        bad = []
        for name in sorted(tile_names):
            member = prefix + str(name) + ".png"
            try:
                data = archive.read(member)
                if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError("invalid PNG signature")
                if hashlib.sha1(data).hexdigest()[:16] != name:
                    raise ValueError("content hash does not match tile filename")
                with Image.open(io.BytesIO(data)) as image:
                    image.verify()
            except Exception as exc:
                bad.append((member, str(exc)))
    if bad:
        say(f"{stage}: WARNING: {len(bad)} invalid basemap tile(s) detected; runtime will draw a coarser parent tile.")
        for member, reason in bad[:5]:
            say(f"  {member}: {reason}")
        if len(bad) > 5:
            say(f"  ... and {len(bad) - 5} more.")
    else:
        say(f"{stage}: all {len(tile_names)} referenced basemap PNG tiles passed signature, hash and image checks.")
    return len(bad)


def refresh_fast_art_manifest(game_dir: Path) -> None:
    """Refresh the live material manifest from the current, non-diagnostic style definitions."""
    sys.path.insert(0, str(ROOT / "earthng"))
    import fast_art

    art_root = fast_art.root(game_dir)
    art_root.mkdir(parents=True, exist_ok=True)
    fast_art.write_manifest(art_root)

    say(f"Refreshed normal fast-art material manifest: {art_root / 'packs.json'}")


def install_surface_probe_app(game_dir: Path) -> None:
    """Install the read-only wheel contact UI app in its required user-folder location."""
    source = ROOT / "mod" / "ui" / "modules" / "apps" / "EarthNGSurfaceProbe"
    if not (source / "app.js").is_file() or not (source / "app.json").is_file():
        raise RuntimeError("EarthNGSurfaceProbe source files are missing.")
    destination = game_dir / "ui" / "modules" / "apps" / "EarthNGSurfaceProbe"
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("app.js", "app.json"):
        shutil.copy2(source / name, destination / name)
    say(f"Installed Surface Probe UI app: {destination}")


def install_build_number_app(game_dir: Path) -> None:
    """Install the independent, compact build-number HUD app."""
    source = ROOT / "mod" / "ui" / "modules" / "apps" / "EarthNGBuildNumber"
    if not (source / "app.js").is_file() or not (source / "app.json").is_file():
        raise RuntimeError("EarthNGBuildNumber source files are missing.")
    destination = game_dir / "ui" / "modules" / "apps" / "EarthNGBuildNumber"
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("app.js", "app.json"):
        shutil.copy2(source / name, destination / name)
    say(f"Installed Build Number UI app: {destination}")


def install_grass_debug_app(game_dir: Path) -> None:
    """Install the hideable grass-streaming diagnostics UI app."""
    source = ROOT / "mod" / "ui" / "modules" / "apps" / "EarthNGGrassDebug"
    if not (source / "app.js").is_file() or not (source / "app.json").is_file():
        raise RuntimeError("EarthNGGrassDebug source files are missing.")
    destination = game_dir / "ui" / "modules" / "apps" / "EarthNGGrassDebug"
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("app.js", "app.json"):
        shutil.copy2(source / name, destination / name)
    # Remove the retired combined info/grass app so it cannot remain as a duplicate HUD.
    legacy = game_dir / "ui" / "modules" / "apps" / "EarthNGModInfo"
    if legacy.exists():
        shutil.rmtree(legacy)
    say(f"Installed Grass Debug UI app: {destination}")


def install_performance_monitor_app(game_dir: Path) -> None:
    """Install the standalone EarthNG Performance Monitor HUD app."""
    source = ROOT / "mod" / "ui" / "modules" / "apps" / "EarthNGPerformanceMonitor"
    if not (source / "app.js").is_file() or not (source / "app.json").is_file():
        raise RuntimeError("EarthNGPerformanceMonitor source files are missing.")
    destination = game_dir / "ui" / "modules" / "apps" / "EarthNGPerformanceMonitor"
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("app.js", "app.json"):
        shutil.copy2(source / name, destination / name)
    say(f"Installed Performance Monitor UI app: {destination}")


def verify_installed_ui_apps(game_dir: Path) -> None:
    """Verify all standalone EarthNG HUD apps landed in the active BeamNG user folder."""
    apps = (
        "EarthNGSurfaceProbe",
        "EarthNGGrassDebug",
        "EarthNGBuildNumber",
        "EarthNGPerformanceMonitor",
    )
    root = game_dir / "ui" / "modules" / "apps"
    failures = []
    for app in apps:
        source = ROOT / "mod" / "ui" / "modules" / "apps" / app
        destination = root / app
        for filename in ("app.json", "app.js"):
            src = source / filename
            dst = destination / filename
            if not src.is_file():
                failures.append(f"missing repository source: {src}")
            elif not dst.is_file():
                failures.append(f"not installed: {dst}")
            elif src.read_bytes() != dst.read_bytes():
                failures.append(f"installed file differs from source: {dst}")
        config = destination / "app.json"
        if config.is_file():
            try:
                json.loads(config.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                failures.append(f"invalid app.json for {app}: {exc}")
    if failures:
        raise RuntimeError("HUD app installation verification failed: " + "; ".join(failures))
    say(f"Verified all four EarthNG HUD apps (app.json + app.js) in {root}")


def install_ecoregion_artifacts(game_dir: Path) -> bool:
    """Install optional RESOLVE query artifacts as a separate unpacked BeamNG mod."""
    sources = {
        "index.json": ROOT / "out" / "ecoregions" / "index.json",
        "index.json.manifest.json": ROOT / "out" / "ecoregions" / "index.json.manifest.json",
        "resolve_2017.geometry.bin": ROOT / "out" / "ecoregions" / "geometry" / "resolve_2017.geometry.bin",
        "resolve_2017.geometry.json": ROOT / "out" / "ecoregions" / "geometry" / "resolve_2017.geometry.json",
    }
    present = [source.is_file() for source in sources.values()]
    if not any(present):
        say("RESOLVE query artifacts are absent; no new unpacked package was installed (any existing package is left untouched).")
        return False
    if not all(present):
        missing = [name for name, exists in zip(sources, present) if not exists]
        raise RuntimeError(
            "RESOLVE artifact package is incomplete; missing: " + ", ".join(missing)
        )

    package_root = game_dir / "mods" / "unpacked" / "earthng_plus_ecoregions"
    artifact_dir = package_root / "earthng_plus_ecoregions" / "ecoregions"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    for name, source in sources.items():
        destination = artifact_dir / name
        temporary = destination.with_name(destination.name + ".tmp")
        try:
            shutil.copy2(source, temporary)
            os.replace(temporary, destination)
        finally:
            if temporary.exists():
                temporary.unlink()
    say(f"Installed unpacked RESOLVE artifacts: {package_root}")
    say("VFS paths begin with /earthng_plus_ecoregions/ecoregions/.")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--game-dir", type=Path,
        help="BeamNG user folder (the folder containing mods/).",
    )
    parser.add_argument("--lang", choices=("en", "uk"), default="en")
    parser.add_argument(
        "--skip-ecoregion-artifacts", action="store_true",
        help="Do not install optional RESOLVE query artifacts; useful for the first baseline game test.",
    )
    args = parser.parse_args()

    game_dir = args.game_dir.expanduser() if args.game_dir else find_game_dir()
    if game_dir is None:
        say("Could not find the BeamNG user folder.")
        say("Pass --game-dir with the path to BeamNG.drive/current.")
        return 2
    if not game_dir.is_dir():
        say(f"BeamNG folder does not exist: {game_dir}")
        return 2

    mods_dir = game_dir / "mods"
    installed_zip = mods_dir / ZIP_NAME
    output_zip = OUT / ZIP_NAME
    if not installed_zip.is_file():
        say(f"Installed baseline not found: {installed_zip}")
        say("Install the official EarthNG planet once with EarthNG.exe, then run this script again.")
        return 2

    try:
        mods_dir.mkdir(parents=True, exist_ok=True)
        ensure_dependencies()
        sys.path.insert(0, str(ROOT / "earthng"))
        import build_mod

        say(f"BeamNG user folder: {game_dir}")
        say("Trying a full planet build from repository sources...")
        try:
            built = build_mod.build(OUT, args.lang)
            say(f"Full build completed: {built}")
        except FileNotFoundError as exc:
            if "Planet assets are missing" not in str(exc):
                raise
            say("Private developer assets are not present; using the installed planet as the baseline.")
            built = patch_installed_planet(installed_zip, output_zip, args.lang)

        if not built.is_file() or built.stat().st_size == 0:
            raise RuntimeError("The builder did not produce a non-empty planet ZIP.")
        verify_archive_markers(built, "Built archive")
        inspect_basemap_images(built, "Built archive")
        with zipfile.ZipFile(built, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError(f"Built planet ZIP is damaged at: {bad}")
            names = set(archive.namelist())
            required = (
                "scripts/earth2road_world/modScript.lua",
                "lua/ge/extensions/e2r/world.lua",
                "lua/ge/extensions/e2r/performance/monitor.lua",
            )
            missing = [name for name in required if name not in names]
            if missing:
                raise RuntimeError("Built planet ZIP is missing required files: " + ", ".join(missing))

        backup = installed_zip.with_suffix(".zip.backup")
        if backup.exists():
            stamp = time.strftime("%Y%m%d-%H%M%S")
            backup = installed_zip.with_name(f"{installed_zip.stem}.{stamp}.zip.backup")
            suffix = 1
            while backup.exists():
                backup = installed_zip.with_name(
                    f"{installed_zip.stem}.{stamp}-{suffix}.zip.backup"
                )
                suffix += 1
        shutil.copy2(installed_zip, backup)
        say(f"Previous planet backed up to: {backup}")

        build_mod.install(built, installed_zip)
        verify_archive_markers(installed_zip, "Installed archive")
        inspect_basemap_images(installed_zip, "Installed archive")
        with zipfile.ZipFile(installed_zip, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError(f"Installed planet ZIP is damaged at: {bad}")
            names = set(archive.namelist())
            required = (
                "scripts/earth2road_world/modScript.lua",
                "lua/ge/extensions/e2r/world.lua",
                "lua/ge/extensions/e2r/performance/monitor.lua",
            )
            missing = [name for name in required if name not in names]
            if missing:
                raise RuntimeError("Installed ZIP is missing required files: " + ", ".join(missing))

        say(f"Installed and verified: {installed_zip}")
        if args.skip_ecoregion_artifacts:
            say("Skipping optional RESOLVE query artifacts as requested.")
        else:
            install_ecoregion_artifacts(game_dir)
        refresh_fast_art_manifest(game_dir)
        install_surface_probe_app(game_dir)
        install_grass_debug_app(game_dir)
        install_build_number_app(game_dir)
        install_performance_monitor_app(game_dir)
        verify_installed_ui_apps(game_dir)
        say("Restart BeamNG.drive to load the updated planet.")
        return 0
    except subprocess.CalledProcessError as exc:
        say(f"Dependency installation failed (exit code {exc.returncode}).")
        return exc.returncode or 1
    except Exception as exc:
        say(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
