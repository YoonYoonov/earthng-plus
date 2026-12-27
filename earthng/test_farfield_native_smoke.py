"""Load the freshly built isolated extension and verify the farfield API surface."""
import importlib
import importlib.machinery
import pathlib
import shutil
import sys
import tempfile


def main():
    root = pathlib.Path(__file__).resolve().parents[1]
    vendor = root / "vendor" / "beamng-earth" / "native"
    pristine = (vendor / "earthfast" / "src" / "farlocal.rs").read_text(encoding="utf-8")
    compat = (vendor / "earthfast-farfield" / "farlocal_compat.rs").read_text(encoding="utf-8")
    old = "grid: grid.into_iter().map(|x| x as f32).collect(),"
    new = "grid: grid.iter().map(|&x| x as f32).collect(),"
    if pristine.count(old) != 1 or compat != pristine.replace(old, new):
        raise SystemExit("farlocal_compat.rs must differ from pristine upstream by exactly the documented iterator line")

    build = vendor / "earthfast-farfield" / "target" / "release"
    candidates = (build / "earthfast.dll", build / "libearthfast.so", build / "libearthfast.dylib")
    binary = next((p for p in candidates if p.is_file()), None)
    if binary is None:
        raise SystemExit(f"built earthfast extension not found in {build}")
    with tempfile.TemporaryDirectory(prefix="earthfast-smoke-", ignore_cleanup_errors=True) as tmp:
        module_file = pathlib.Path(tmp) / ("earthfast" + importlib.machinery.EXTENSION_SUFFIXES[0])
        shutil.copy2(binary, module_file)
        sys.path.insert(0, tmp)
        module = importlib.import_module("earthfast")
        expected = (
            "far_local_mesh", "far_axes", "far_surface_points", "far_grid_triangles",
            "far_skirt_depth", "far_horizon_radius", "far_select", "far_select_global",
            "far_last_global_select", "far_swap_groups", "far_global_select",
            "far_global_mesh", "far_clip_mesh", "far_global_coordinates", "geo_tile_info",
            "far_pvs", "far_pvs_tex_px", "view_distances", "geodetic_to_enu",
            "geodetic_to_enu_c", "enu_to_geodetic", "enu_to_geodetic_c",
        )
        missing = [name for name in expected if not callable(getattr(module, name, None))]
        if missing:
            raise SystemExit("missing native farfield exports: " + ", ".join(missing))
        if hasattr(module, "VERSION"):
            raise SystemExit("partial farfield extension must not advertise full upstream VERSION")
        print(f"loaded {module.__file__}; verified {len(expected)} farfield exports; no fake VERSION")


if __name__ == "__main__":
    main()
