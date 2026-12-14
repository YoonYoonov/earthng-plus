#!/usr/bin/env python3
"""Build and install the local EarthNG planet mod into BeamNG.drive.

Usage:
    python install.py
    python install.py --game-dir "D:/BeamNG/BeamNG.drive/current"
    python install.py --lang uk
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "mod"
ZIP_NAME = "earthng_planet.zip"


def say(message: str) -> None:
    print(f"[EarthNG] {message}", flush=True)


def find_game_dir() -> Path | None:
    candidates: list[Path] = []
    explicit = os.environ.get("BEAMNG_USER_FOLDER")
    if explicit:
        candidates.append(Path(explicit).expanduser())
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.extend([
            Path(local) / "BeamNG" / "BeamNG.drive" / "current",
            Path(local) / "BeamNG.drive" / "current",
        ])
    candidates.extend([
        Path.home() / ".local/share/BeamNG/BeamNG.drive/current",
        Path.home() / ".steam/steam/steamapps/compatdata/284160/pfx/drive_c/users/steamuser/AppData/Local/BeamNG/BeamNG.drive/current",
    ])
    for candidate in candidates:
        if (candidate / "mods").is_dir():
            return candidate
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


def ensure_build_dependencies() -> None:
    try:
        import PIL  # noqa: F401
    except ImportError:
        requirements = ROOT / "requirements-fast.txt"
        if not requirements.is_file():
            raise RuntimeError("requirements-fast.txt is missing.")
        say("Installing the Python packages required by the builder...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements)
        ])


def patch_existing_planet(base_zip: Path, output_zip: Path, lang: str) -> None:
    """Use the installed planet as a baseline when private developer art is unavailable.

    Local mod/ files replace matching files in the baseline. Generated level files are
    refreshed by build_mod.level_files(). This keeps the large prebuilt art and basemap.
    """
    sys.path.insert(0, str(ROOT / "earthng"))
    import build_mod

    replacements: dict[str, bytes] = {}
    for source in (ROOT / "mod").rglob("*"):
        if not source.is_file():
            continue
        name = source.relative_to(ROOT / "mod").as_posix()
        if name.startswith((
            "earthng/countries/", "earthng/planet/maps/", "earthng/planet/far/"
        )) or name == "earthng/planet/guide.json":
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
            if source_zip.testzip() is not None:
                raise RuntimeError(f"The existing planet archive is damaged: {base_zip}")
            entries = {item.filename: source_zip.read(item.filename)
                       for item in source_zip.infolist() if not item.is_dir()}
        entries.update(replacements)
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=6) as target_zip:
            for name, data in entries.items():
                target_zip.writestr(name, data)
        with zipfile.ZipFile(temporary, "r") as check:
            bad = check.testzip()
            if bad:
                raise RuntimeError(f"Built archive failed validation at {bad}")
        os.replace(temporary, output_zip)
    finally:
        if temporary.exists():
            temporary.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and install the EarthNG mod.")
    parser.add_argument("--game-dir", type=Path, help="BeamNG user folder (the folder containing mods/).")
    parser.add_argument("--lang", choices=("en", "uk"), default="en")
    args = parser.parse_args()

    game_dir = args.game_dir.expanduser() if args.game_dir else find_game_dir()
    if game_dir is None:
        say("Could not find the BeamNG user folder.")
        say("Run again with: python install.py --game-dir <path-to-BeamNG.drive-current>")
        return 2
    if not game_dir.is_dir():
        say(f"BeamNG folder does not exist: {game_dir}")
        return 2

    mods_dir = game_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    installed_zip = mods_dir / ZIP_NAME
    output_zip = OUT / ZIP_NAME

    try:
        ensure_build_dependencies()
        sys.path.insert(0, str(ROOT / "earthng"))
        import build_mod

        say(f"BeamNG user folder: {game_dir}")
        say("Trying a full build from the repository sources...")
        try:
            built = build_mod.build(OUT, args.lang)
            say(f"Full build completed: {built}")
        except FileNotFoundError as exc:
            if "Planet assets are missing" not in str(exc):
                raise
            if not installed_zip.is_file():
                raise RuntimeError(
                    "This checkout does not contain the private developer art, and there is no "
                    f"existing {ZIP_NAME} to use as a baseline.\n"
                    "Install the planet once with the official EarthNG.exe, then run this script "
                    "again. After that, local mod/ changes can be patched into that installed planet."
                ) from exc
            say("Developer art is not present in this checkout.")
            say("Using the currently installed planet as the baseline and applying local mod/ changes.")
            patch_existing_planet(installed_zip, output_zip, args.lang)
            built = output_zip

        if not built.is_file() or built.stat().st_size == 0:
            raise RuntimeError("The builder did not produce a valid planet ZIP.")
        # Fail loudly if the source widget was not packaged into the ZIP.
        widget_path = "lua/ge/extensions/e2r/updateBanner.lua"
        world_path = "lua/ge/extensions/e2r/world.lua"
        with zipfile.ZipFile(built, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise RuntimeError(f"Built planet ZIP is damaged at: {bad}")
            names = set(archive.namelist())
            missing = [name for name in (widget_path, world_path) if name not in names]
            if missing:
                raise RuntimeError(
                    "The build ZIP is missing required EarthNG Lua files: " + ", ".join(missing)
                )
            widget_source = archive.read(widget_path).decode("utf-8")
            world_source = archive.read(world_path).decode("utf-8")
            if "EARTHNG TEST: UPDATE OK" not in widget_source:
                raise RuntimeError("The standalone update banner source is missing from the build ZIP.")
            if "require('ge/extensions/e2r/updateBanner')" not in world_source or "M.updateBanner.draw(im)" not in world_source:
                raise RuntimeError("world.lua does not load and draw the standalone update banner.")
            say(f"Build verification passed: {widget_path} ({len(widget_source)} bytes)")
            say(f"Build verification passed: {world_path} ({len(world_source)} bytes)")

        if installed_zip.exists():
            backup = installed_zip.with_suffix(".zip.backup")
            if not backup.exists():
                shutil.copy2(installed_zip, backup)
                say(f"Previous planet backed up to: {backup}")
        build_mod.install(built, installed_zip)
        # Verify the actual destination, not just the intermediate build artifact.
        with zipfile.ZipFile(installed_zip, "r") as installed:
            installed_names = set(installed.namelist())
            if widget_path not in installed_names or world_path not in installed_names:
                raise RuntimeError("Installed ZIP is missing the standalone banner files.")
            installed_widget = installed.read(widget_path).decode("utf-8")
            installed_world = installed.read(world_path).decode("utf-8")
            if "EARTHNG TEST: UPDATE OK" not in installed_widget:
                raise RuntimeError("Installed ZIP does not contain the expected banner text.")
            if "M.updateBanner.draw(im)" not in installed_world:
                raise RuntimeError("Installed world.lua does not call the banner widget.")
        say(f"Installed ZIP verified: {installed_zip}")
        say(f"  - {widget_path}")
        say(f"  - {world_path}")
        say(f"  - banner text found inside installed archive")

        legacy = mods_dir / "earth2road_world.zip"
        if legacy.exists():
            disabled = mods_dir / "earth2road_world.zip.disabled"
            if not disabled.exists():
                legacy.rename(disabled)
                say(f"Disabled legacy mod: {disabled}")

        say("Restart BeamNG.drive to load the updated mod.")
        return 0
    except subprocess.CalledProcessError as exc:
        say(f"Dependency installation failed (exit code {exc.returncode}).")
        return exc.returncode or 1
    except Exception as exc:
        say(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
