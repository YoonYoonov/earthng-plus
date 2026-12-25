# Infrastructure Adaptation Audit

Date: 2026-12-25
Working branch: `feature/nextgen-terrain`
Repository: `YoonYoonov/earthng-plus`

## Executive decision

Do not replace EarthNG Plus's road, bridge or tunnel system wholesale with BeamNG.Earth code.

The current EarthNG branch already has a substantial, integrated infrastructure-height pipeline. It solves road profiles against the active DEM, treats bridges and tunnels as separate vertical-geometry cases, exports solved profiles into map packs, and reconciles the generated ground mesh with road surfaces at runtime. The first NextGen Terrain implementation should preserve and feed this system with the new terrain source. Improvements should be targeted and evidence-led.

BeamNG.Earth remains a valuable reference for ground grading under roads and for visual/physical consistency, but its `grading.py` is not a drop-in replacement for EarthNG's existing solver and runtime.

## EarthNG Plus: verified existing path

### 1. DEM-driven road profile solve

Files inspected:

- `earthng/fast_sources.py`
- `earthng/fast_profile.py`
- `earthng/build_country.py`

The source-index builder creates a terrain mosaic from the selected DEM and calls:

```python
profiles, node_h = fast_profile.solve(
    segments,
    lambda q: mosaic.sample(q, missing=True),
    emit=emit,
)
```

The solver runs across the road graph rather than solving isolated road fragments. It uses 20 m stations, shared graph-node heights, grade and grade-change smoothing, and constraints for bridge spans, tunnels, road crossings, and underpasses. It also accounts for maximum road grades and avoids bridge-deck sag between abutments.

The source-index cache identity includes the DEM tile file size and modification time, as well as the profile solver mode. Replacing the underlying DEM tiles therefore changes the source identity and causes the road profiles to be rebuilt when the source index is regenerated.

### 2. Profile export into map packs

`earthng/build_country.py` converts each solved road profile into road points. It preserves original geometry/profile knots and adds samples along long segments at up to 20 m spacing. Each exported point receives interpolated X/Y/Z from the road geometry and solved profile.

The terrain grid is exported separately. The runtime therefore receives both the DEM surface and the road's independently solved vertical profile.

### 3. Runtime ground-to-road reconciliation

File inspected:

- `mod/lua/ge/extensions/e2r/generator.lua`

The runtime builds a global ground lattice from the pack terrain. Its `pulled()` function blends the DEM toward nearby ground-road profiles within configurable pull distances. Bridge and tunnel segments are excluded from this ground pull. A later ground-mesh pass lowers terrain triangles where needed so the generated ground does not intrude through road, sidewalk or junction geometry.

The same generated ground function is used by terrain-related runtime systems, rather than independently moving the road mesh to every DEM sample.

This is already a form of road/terrain reconciliation. It is not identical to BeamNG.Earth's explicit graded-DEM implementation, and the two approaches should be compared before changing the current behaviour.

### 4. Bridges

The profile solver classifies bridge segments separately from ground roads. It solves connected bridge spans between abutments, prevents the deck from sagging into valleys, and calculates clearance where a bridge crosses another road. Runtime bridge structures are generated from the road's solved geometry and bridge tags.

Relevant code:

- `earthng/fast_profile.py`
- `mod/lua/ge/extensions/e2r/generator.lua`
- `earthng/test_bridge_structures.py`

The existing bridge geometry should remain the default. New DEM data must trigger a fresh profile solve so bridge approaches and abutments are reconciled against the new terrain.

### 5. Tunnels

The profile solver treats real tunnels separately, including tunnel depth, approach transitions and underpass clearance. Runtime code can reclassify tunnel-tagged ways that are actually building passages or exposed surface roads. Real tunnels receive a tube, portals, roof handling and a terrain cut/bore so the ground mesh does not fill the tunnel interior.

Relevant code:

- `earthng/fast_profile.py`
- `mod/lua/ge/extensions/e2r/generator.lua`
- `earthng/test_bridge_structures.py` (bridge-focused structure coverage; not a claim of complete tunnel validation)

The existing tunnel system should be preserved. The new terrain must be checked against the tube and portal geometry, not used as a reason to move the tunnel floor blindly.

## BeamNG.Earth reference: what is worth comparing

Upstream repository: https://github.com/TecnaGamer/BeamNG.Earth

Pinned inspection revision: `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b` (main, inspected 2026-12-25).

Files inspected:

- `server/grading.py`
- `server/roadmesh.py`
- `docs/ARCHITECTURE.md`
- `server/README.md`

The reference grading approach:

- samples the road centreline from the DEM at 2 m intervals;
- smooths the profile along the road (12 m Gaussian sigma for ordinary built roads in the inspected configuration);
- makes the ground flat across the carriageway and a 1 m shoulder;
- blends back to natural terrain using a 1:2 cut/fill slope, with transition width clamped to 2–12 m;
- blends overlapping road/junction targets by distance;
- excludes bridges, tunnels and off-ground road segments.

BeamNG.Earth's road mesh is draped on the same graded elevation function used by its physics terrain. This is an important consistency principle. However, its companion-server architecture, terrain representation and road renderer differ from EarthNG Plus, so copying `grading.py` directly would not be a safe first move.

## Decisions for NextGen Terrain

1. **Keep `fast_profile.py` as the source of truth for road vertical profiles** unless later comparison proves a specific defect.
2. **Regenerate the source index and road profiles whenever the DEM source or DEM tiles change.** Do not reuse stale solved profiles against a new terrain.
3. **Keep EarthNG's road geometry, junctions, markings, materials, bridge models and tunnel meshes.**
4. **Preserve the runtime distinction between ground roads, bridges and tunnels.**
5. **Compare BeamNG's explicit grading with EarthNG's existing `pulled()` + ground-mesh lowering path.** If the reference method is better, adapt the algorithm to EarthNG's grid/runtime rather than transplanting the entire module.
6. **Keep testing lightweight.** Static code/format checks are appropriate during implementation; full game tests are deferred to the user unless a specific blocker cannot be diagnosed otherwise.

## Immediate implementation sequence

1. Finish tracing the DEM acquisition -> source-index -> profile solve -> map-pack -> Lua runtime path.
2. Implement the improved DEM source/normalization pipeline while retaining the existing source-index and road-profile contracts.
3. Ensure a DEM update invalidates and rebuilds all dependent source indexes and map packs.
4. Add an optional or controlled BeamNG-style road-grading path only after the current ground-pull behaviour is understood end to end.
5. Give the user a build for in-game validation before spending time on broad automated test suites.

## Verification boundary

This document records a source-code audit only. No game session, map-pack regeneration, runtime test, or automated test suite was run during this audit.
