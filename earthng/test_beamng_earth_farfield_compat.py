import importlib.util
import pathlib
import types
import unittest


MODULE = pathlib.Path(__file__).resolve().parents[1] / "earthng" / "beamng_earth_farfield_compat.py"
SPEC = importlib.util.spec_from_file_location("beamng_earth_farfield_compat", MODULE)
COMPAT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COMPAT)


class NativeMissing(RuntimeError):
    pass


class FarfieldCompatTests(unittest.TestCase):
    def make_fast(self, names):
        native = types.SimpleNamespace(**{name: (lambda *a, **k: None) for name in names})
        calls = []
        def original(version, what):
            calls.append((version, what))
            if version > 100:
                raise NativeMissing("strict upstream version check")
        return types.SimpleNamespace(_ef=native, NativeMissing=NativeMissing,
                                     require=original), calls

    def test_farfield_capability_does_not_claim_global_upstream_version(self):
        names = {
            "far_select", "far_select_global", "far_last_global_select",
            "view_distances", "far_skirt_depth", "geo_tile_info",
            "far_global_coordinates", "far_global_select", "far_box_cover",
            "far_overlap_pairs", "far_global_mesh", "far_clip_mesh",
            "far_horizon_radius", "far_surface_points", "far_grid_triangles",
            "far_axes", "far_local_mesh",
        }
        fast, calls = self.make_fast(names)
        COMPAT.install(fast)
        fast.require(540, "the far field's selection")
        fast.require(578, "far tile geometry")
        self.assertEqual(calls, [])

    def test_missing_farfield_symbol_fails_with_capability_name(self):
        fast, _ = self.make_fast({"far_local_mesh"})
        COMPAT.install(fast)
        with self.assertRaisesRegex(NativeMissing, "far_axes"):
            fast.require(578, "far tile geometry")

    def test_non_farfield_version_checks_remain_upstream_strict(self):
        fast, calls = self.make_fast({"far_local_mesh"})
        COMPAT.install(fast)
        with self.assertRaisesRegex(NativeMissing, "strict upstream"):
            fast.require(703, "road kernel")
        self.assertEqual(calls, [(703, "road kernel")])


if __name__ == "__main__":
    unittest.main()
