"""Mixed-LOD boundary topology tests for the offline far-tile stitcher."""
import unittest
import numpy as np

from far_tile_stitch import stitch_tile


def tile(level, bounds, edge_values, z_origin=100.0):
    x0, y0, x1, y1 = bounds
    n = 3
    xs = np.linspace(0.0, x1 - x0, n)
    ys = np.linspace(0.0, y1 - y0, n)
    positions = []
    normals = []
    palette = []
    planar = []
    surface = np.empty((n, n), dtype=float)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            z = z_origin + y
            if abs(x - (x1 - x0)) < 1e-8:
                z = edge_values[j]
            surface[j, i] = z
            positions.append([x, y, z - z_origin])
            normals.append([0.0, 0.0, 1.0])
            palette.append([0.2, 0.5])
            planar.append([x / max(x1 - x0, 1), y / max(y1 - y0, 1)])
    faces = []
    for j in range(n - 1):
        for i in range(n - 1):
            bl = j*n+i
            br, tl, tr = bl+1, bl+n, bl+n+1
            faces.extend([[bl, br, tr], [bl, tr, tl]])
    # Original skirts: duplicate each edge's vertices below the surface.
    for run in ([0,1,2], [2,5,8], [8,7,6], [6,3,0]):
        previous = None
        for top in run:
            low = len(positions)
            p = positions[top]
            positions.append([p[0], p[1], p[2]-2.0])
            normals.append(normals[top][:])
            palette.append(palette[top][:])
            planar.append(planar[top][:])
            if previous:
                lt, ll = previous
                faces.extend([[lt,ll,top],[top,ll,low]])
            previous = (top,low)
    return {
        "level": level, "bounds": list(bounds),
        "mesh": {
            "positions": np.asarray(positions), "normals": np.asarray(normals),
            "palette_uv": np.asarray(palette), "planar_uv": np.asarray(planar),
            "triangles": np.asarray(faces, dtype=np.uint32),
            "surface": surface, "z_origin": z_origin, "skirt_depth": 2.0,
        },
    }


class MixedLodStitchTests(unittest.TestCase):
    def test_inserts_fine_boundary_sample_and_splits_incident_triangle(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        fine = tile(4, (4.0, 0.0, 6.0, 2.0), [100.0, 101.0, 102.0])
        # Fine edge is the canonical source and differs slightly at coarse lattice knots.
        fine["mesh"]["surface"][:, 0] += 0.1
        fine["mesh"]["positions"][[0, 3, 6], 2] += 0.1
        before = len(coarse["mesh"]["positions"])
        stitch_tile(coarse, [fine])
        mesh = coarse["mesh"]
        # Fine-only y=1 sample is inserted at coarse local x=4.
        matches = [i for i,p in enumerate(mesh["positions"])
                   if abs(p[0]-4.0)<1e-8 and abs(p[1]-1.0)<1e-8 and abs(p[2]-1.0)<1e-8]
        self.assertEqual(len(matches), 1)
        self.assertAlmostEqual(mesh["positions"][matches[0]][2], 1.0)
        # Existing coarse edge knots are snapped to the same canonical profile.
        low_knot = next(p for p in mesh["positions"]
                        if abs(p[0]-4.0)<1e-8 and abs(p[1])<1e-8)
        high_knot = next(p for p in mesh["positions"]
                         if abs(p[0]-4.0)<1e-8 and abs(p[1]-2.0)<1e-8)
        self.assertAlmostEqual(low_knot[2], 0.1)
        self.assertAlmostEqual(high_knot[2], 2.1)
        self.assertGreater(len(mesh["positions"]), before)
        self.assertTrue(all(int(i) < len(mesh["positions"]) for i in mesh["triangles"].ravel()))
        # Surface triangles retain positive XY winding after edge subdivision.
        for face in mesh["triangles"]:
            points = mesh["positions"][face]
            area2 = ((points[1, 0] - points[0, 0]) * (points[2, 1] - points[0, 1])
                     - (points[1, 1] - points[0, 1]) * (points[2, 0] - points[0, 0]))
            if abs(area2) > 1e-8:  # skirts are vertical and degenerate in XY
                self.assertGreater(area2, 0.0)
        # No original long boundary edge from y=0 to y=2 remains in surface triangles.
        for face in mesh["triangles"]:
            points = mesh["positions"][face]
            for a,b in zip(points, np.roll(points, -1, axis=0)):
                self.assertFalse(
                    abs(a[0]-4.0)<1e-8 and abs(b[0]-4.0)<1e-8
                    and {round(a[1],6), round(b[1],6)} == {0.0,2.0}
                    and a[2] >= -1e-8 and b[2] >= -1e-8
                )


    def test_boundary_edge_chain_has_no_t_junction_after_stitch(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        fine = tile(4, (4.0, 0.0, 6.0, 2.0), [100.0, 101.0, 102.0])
        stitch_tile(coarse, [fine])
        mesh = coarse["mesh"]
        boundary_edges = set()
        for face in mesh["triangles"]:
            points = mesh["positions"][face]
            for a, b in zip(points, np.roll(points, -1, axis=0)):
                if (abs(a[0] - 4.0) < 1e-8 and abs(b[0] - 4.0) < 1e-8
                        and a[2] >= -1e-8 and b[2] >= -1e-8):
                    lo, hi = sorted((round(float(a[1]), 6), round(float(b[1]), 6)))
                    if hi - lo > 1e-8:
                        boundary_edges.add((lo, hi))
        self.assertEqual(boundary_edges, {(0.0, 1.0), (1.0, 2.0), (2.0, 4.0)})
        # Every finer-neighbour knot must be a true endpoint in the coarse surface.
        endpoints = {v for edge in boundary_edges for v in edge}
        self.assertTrue({0.0, 1.0, 2.0, 4.0}.issubset(endpoints))


    def test_partial_edge_overlap_uses_bracketing_coarse_vertices(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        fine = tile(4, (4.0, 1.0, 6.0, 3.0), [100.0, 101.0, 102.0])
        # The fine tile touches only the middle half of the coarse max-X edge.
        fine["mesh"]["surface"][:, 0] = [101.0, 102.0, 103.0]
        fine["mesh"]["positions"][[0, 3, 6], 2] = [1.0, 2.0, 3.0]
        stitch_tile(coarse, [fine])
        positions = coarse["mesh"]["positions"]
        for y, z in ((1.0, 1.0), (2.0, 2.0), (3.0, 3.0)):
            self.assertTrue(any(abs(p[0] - 4.0) < 1e-8
                                and abs(p[1] - y) < 1e-8
                                and abs(p[2] - z) < 1e-8 for p in positions),
                            f"missing canonical partial-overlap sample at y={y}")
        self.assertTrue(all(int(i) < len(positions) for i in coarse["mesh"]["triangles"].ravel()))

    def test_stitch_output_is_deterministic_and_attribute_arrays_stay_aligned(self):
        def build():
            coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
            fine = tile(4, (4.0, 0.0, 6.0, 2.0), [100.0, 101.0, 102.0])
            stitch_tile(coarse, [fine])
            return coarse["mesh"]
        a, b = build(), build()
        for name in ("positions", "normals", "palette_uv", "planar_uv", "triangles"):
            np.testing.assert_array_equal(a[name], b[name])
        count = len(a["positions"])
        self.assertEqual(len(a["normals"]), count)
        self.assertEqual(len(a["palette_uv"]), count)
        self.assertEqual(len(a["planar_uv"]), count)
        self.assertTrue(np.isfinite(a["positions"]).all())
        self.assertTrue(np.isfinite(a["normals"]).all())
        self.assertTrue(np.isfinite(a["palette_uv"]).all())
        self.assertTrue(np.isfinite(a["planar_uv"]).all())
        used = set(map(int, a["triangles"].ravel()))
        self.assertEqual(used, set(range(count)), "stitched output must not retain orphaned skirt vertices")

    def test_same_level_and_non_adjacent_tiles_are_unchanged(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        same = tile(5, (4.0, 0.0, 8.0, 4.0), [100.0, 102.0, 104.0])
        before = coarse["mesh"]["positions"].copy()
        stitch_tile(coarse, [same])
        np.testing.assert_array_equal(coarse["mesh"]["positions"], before)



    def test_all_four_edge_orientations_receive_fine_samples(self):
        cases = [
            ("minx", (-2.0, 0.0, 0.0, 2.0), (0.0, 1.0), 1.0),
            ("maxx", (4.0, 0.0, 6.0, 2.0), (4.0, 1.0), 1.0),
            ("miny", (0.0, -2.0, 2.0, 0.0), (1.0, 0.0), 1.0),
            ("maxy", (0.0, 4.0, 2.0, 6.0), (1.0, 4.0), 5.0),
        ]
        for side, fine_bounds, inserted_xy, expected_z in cases:
            with self.subTest(side=side):
                coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
                fine = tile(4, fine_bounds, [100.0, 101.0, 102.0])
                surface = fine["mesh"]["surface"]
                pos = fine["mesh"]["positions"]
                if side == "minx":
                    surface[:, 2] = [100.0, 101.0, 102.0]
                    pos[[2, 5, 8], 2] = [0.0, 1.0, 2.0]
                elif side == "maxx":
                    surface[:, 0] = [100.0, 101.0, 102.0]
                    pos[[0, 3, 6], 2] = [0.0, 1.0, 2.0]
                elif side == "miny":
                    surface[2, :] = [100.0, 101.0, 102.0]
                    pos[[6, 7, 8], 2] = [0.0, 1.0, 2.0]
                else:
                    surface[0, :] = [104.0, 105.0, 106.0]
                    pos[[0, 1, 2], 2] = [4.0, 5.0, 6.0]
                stitch_tile(coarse, [fine])
                self.assertTrue(any(abs(p[0]-inserted_xy[0])<1e-8
                                    and abs(p[1]-inserted_xy[1])<1e-8
                                    and abs(p[2]-expected_z)<1e-8
                                    for p in coarse["mesh"]["positions"]))

    def test_multiple_fine_neighbours_expand_one_coarse_edge(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        lower = tile(4, (4.0, 0.0, 6.0, 2.0), [100.0, 101.0, 102.0])
        upper = tile(4, (4.0, 2.0, 6.0, 4.0), [102.0, 103.0, 104.0])
        upper["mesh"]["surface"][:, 0] = [102.0, 103.0, 104.0]
        upper["mesh"]["positions"][[0, 3, 6], 2] = [2.0, 3.0, 4.0]
        stitch_tile(coarse, [lower, upper])
        positions = coarse["mesh"]["positions"]
        for y, z in ((1.0, 1.0), (3.0, 3.0)):
            self.assertTrue(any(abs(p[0]-4.0)<1e-8 and abs(p[1]-y)<1e-8
                                and abs(p[2]-z)<1e-8 for p in positions))

    def test_conflicting_fine_neighbours_are_rejected(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        first = tile(4, (4.0, 0.0, 6.0, 2.0), [100.0, 101.0, 102.0])
        second = tile(4, (4.0, 2.0, 6.0, 4.0), [102.0, 103.0, 104.0])
        second["mesh"]["surface"][:, 0] = [102.0, 103.0, 104.0]
        # Two fine tiles overlap at the join but disagree on its canonical elevation.
        second["mesh"]["surface"][0, 0] += 1.0
        with self.assertRaisesRegex(ValueError, "disagree"):
            stitch_tile(coarse, [first, second])

    def test_conflicting_neighbours_at_coarse_corner_are_rejected(self):
        coarse = tile(5, (0.0, 0.0, 4.0, 4.0), [100.0, 102.0, 104.0])
        right = tile(4, (4.0, 0.0, 6.0, 2.0), [100.0, 101.0, 102.0])
        right["mesh"]["surface"][:, 0] = [100.0, 101.0, 102.0]
        right["mesh"]["positions"][[0, 3, 6], 2] = [0.0, 1.0, 2.0]
        bottom = tile(4, (2.0, -2.0, 4.0, 0.0), [100.0, 101.0, 102.0])
        bottom["mesh"]["surface"][-1, :] = [103.0, 104.0, 105.0]
        bottom["mesh"]["positions"][[6, 7, 8], 2] = [3.0, 4.0, 5.0]
        # Both fine neighbours include the coarse tile's (4, 0) corner but
        # report different source elevations there.
        with self.assertRaisesRegex(ValueError, "shared corner elevation"):
            stitch_tile(coarse, [right, bottom])

    def test_negative_world_coordinates_are_converted_to_local_mesh_space(self):
        coarse = tile(5, (-8.0, -4.0, -4.0, 0.0), [100.0, 102.0, 104.0])
        fine = tile(4, (-4.0, -4.0, -2.0, -2.0), [100.0, 101.0, 102.0])
        stitch_tile(coarse, [fine])
        self.assertTrue(any(abs(p[0]-4.0)<1e-8 and abs(p[1]-1.0)<1e-8
                            for p in coarse["mesh"]["positions"]))


if __name__ == "__main__":
    unittest.main()
