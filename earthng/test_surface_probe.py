from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SurfaceProbeTests(unittest.TestCase):
    def test_world_probes_player_wheel_contact_materials(self):
        source = (ROOT / "mod/lua/ge/extensions/e2r/world.lua").read_text(encoding="utf8")
        self.assertIn("function M.surfaceProbeResult(encoded)", source)
        self.assertIn("function M.surfaceProbeStep()", source)
        self.assertIn("particles.getMaterialsParticlesTable()", source)
        self.assertIn("wheel.contactMaterialID1", source)
        self.assertIn("wheel.contactMaterialID2", source)
        self.assertIn("if id1 == 4 then id1, id2 = id2, id1 end", source)
        self.assertIn("guihooks.trigger('EarthNGSurfaceProbe', data)", source)

    def test_surface_probe_overlay_displays_reported_physics_material(self):
        app = ROOT / "mod/ui/modules/apps/EarthNGSurfaceProbe/app.js"
        manifest = ROOT / "mod/ui/modules/apps/EarthNGSurfaceProbe/app.json"
        source = app.read_text(encoding="utf8")
        self.assertTrue(manifest.is_file())
        self.assertIn("EarthNGSurfaceProbe", source)
        self.assertIn("wheel.name1", source)
        self.assertIn("wheel.id1", source)


if __name__ == "__main__":
    unittest.main()
