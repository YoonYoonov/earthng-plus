# Phase 7 — Runtime ecological context provider audit

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: audit of data already available to the Lua tile builder, followed by implementation of the evidence-gated adapter and offline dataset contract. No generator or spawn-path integration.

## Finding

The generator already receives several useful *local habitat clues*, but it does not currently have a trustworthy global community classifier.

The evidence-gated provider adapter and compact offline tile reader now exist as standalone modules. They validate provenance and can return `unresolved`, but they do not source or classify geography. They must not turn a climate group, longitude band, city anchor or generic OSM polygon into a species/community claim.

In particular, the current 11-profile registry constrains profiles by RESOLVE ECO_ID, but the runtime has no global RESOLVE/ecoregion polygon or raster lookup. The Phase 4 reference-point results are research evidence, not a spatial runtime dataset. Therefore a globally correct `communityKey` cannot yet be produced for arbitrary tiles.

## Existing runtime evidence

The audit reviewed `generator.lua`, `biome.lua`, `flora.lua`, `vegetation_context.lua` and `vegetation_registry.lua` on this branch.

### 1. Mapped areas: strongest local habitat evidence

The tile builder's `collect()` produces `lists.areas`. The generator builds a 100 m spatial cover index from areas whose kinds are in `CLAIM` (plus residential), then `coverAt(x, y)` returns the winning `area.kind` and the original area record.

The area record retains `area.tags`, so habitat-relevant OSM semantics can be inspected without re-parsing source geometry. Existing code already uses:
- `area.kind`: forest, meadow, scrub, heath, wetland, orchard, park, farmland, residential, water and other mapped cover classes.
- `tags.leaf_type` / `tags.wood`: needle-leaved, broad-leaved, mixed or deciduous forest structure.
- `tags.wetland`: currently distinguishes bog from other wetland behaviour in the flora stand path.
- `tags.water` / `tags.waterway`: water-body and channel semantics.
- `tags.landuse`, `tags.natural`, `tags.leisure` and other original tags: useful provenance and classification evidence where present.

The generator also recognizes satellite-derived cover areas by a `tags.source` value containing `worldcover`. These areas are deliberately assigned a lower cover priority than mapped areas. They are coarse land-cover evidence, not species or detailed habitat evidence.

Important limits:
- `forest` alone does not distinguish natural forest from plantation, nor does it identify a regional plant community.
- OSM `landuse=forest` and `natural=wood` must not automatically be treated as proof of unmanaged/wild origin. Mapping conventions and local accuracy vary.
- Missing tags mean unknown, not a default habitat.
- A WorldCover forest/shrub/grass class is a broad cover observation, not a botanical inventory.

### 2. Terrain and elevation

The build has access to the tile's terrain grids and sampled ground:
- `rawHeight(x, y)` / `ground(x, y)`: elevation.
- `groundNormal()` and `bio.normal()`: local slope and aspect proxies.
- `bio.zone()`: existing Flora Pack zone logic, with longitude/latitude from `BLD.lonlat(options.geo, x, y)`.

These support elevation bands, slope exposure, treeline constraints and terrain transitions. They do **not** identify geology, soil chemistry, salinity, substrate depth or soil moisture. Do not infer kwongan, white-sand campina, serpentine/fynbos, saline basin or similar edaphic habitats from slope/elevation alone.

### 3. Climate

`biome.lua` reads the EKG1 Köppen-Geiger climate grid through `options.geo`. The generator caches a climate place per 100 m bin and exposes broad group, class, treeline, snowline and related climate properties.

Climate is suitable for plausibility checks and broad vegetation structure. It is not a community or habitat key:
- one climate group spans multiple realms and ecoregions;
- adjacent locations can have different habitats under the same climate;
- the Phase 4 sample matrix already documents several climate/ecoregion divergences.

Climate must remain a constraint or fallback for broad ground appearance, never the source of a precise `communityKey`.

### 4. Hydrology and wetness

The generator retains mapped water and wetland areas, and has a local proximity helper (`bio.wet`) that detects points near water/wetland boundaries. Wetland tags can distinguish at least some wetland forms (for example, bog).

This can support a conservative riparian/wetland flag and local wetness context. It cannot reliably distinguish Amazon white-water várzea from black-water igapó without water chemistry/type or a more specific mapped classification. Proximity to any water is not itself proof of riparian forest.

### 5. Existing mapped and authored vegetation origins

The current generator has separate paths for:
- mapped tree rows (`natural=tree_row`) and their source line identity;
- mapped forest/wetland/open-ground scatter candidates;
- managed town, residential, park, garden and orchard planting;
- manual/editor-authored objects.

These paths must stay distinct. The existing `editorItems` contract does not, by itself, establish ecological metadata. Only explicit authored fields in a documented schema may override inferred context. A mapped tree point or row is not a wild community sample.

## What is missing

| Required context | Current runtime evidence | Status |
|---|---|---|
| Broad climate | EKG1 via `biome.lua` | Available |
| Elevation / slope / aspect proxy | DEM and ground normals | Available |
| Mapped land cover | `lists.areas`, `coverAt`, WorldCover source areas | Available, variable coverage |
| Forest structure | OSM `leaf_type` / `wood` tags | Partial |
| Wetland subtype | OSM `wetland` tags | Partial |
| Riparian proximity | Water/wetland polygon edge bins | Available as proximity only |
| Regional ecoregion / realm | No global runtime spatial layer found | Missing |
| Soil / geology / substrate | No dependable runtime source found | Missing |
| Fire / disturbance history | No dependable runtime source found | Missing |
| Managed vs genuinely wild status | Some origin and land-use tags; incomplete mapping | Partial |
| Species native-range verification | No runtime species-range dataset | Missing |

## Proposed provider contract

Keep the provider separate from the resolver and registry. The provider should consume a point/tile context and return evidence, not select meshes.

A successful result should contain:
- `communityKey`: only when a shipped, versioned ecoregion/community spatial source supports it, or when explicitly authored.
- `habitatKey`: only when local mapped cover/tags and any required terrain/hydrology evidence support an exact registry habitat.
- `landUseKey`: explicit `wild`, `managed` or `mapped`; never assume wild because a tag is absent.
- `confidence`: a bounded, documented confidence class, not an unexplained numeric score.
- `provenance`: source identifiers, source version, source feature/raster class, and the evidence fields used.
- optional context fields: ecoregion ID, biome/climate, elevation band, wetness, substrate and disturbance where actually available.

A provider failure or insufficient evidence must return a structured unresolved result with a reason such as:
- `missing_ecoregion_source`
- `missing_local_habitat`
- `ambiguous_land_use`
- `conflicting_sources`
- `unsupported_habitat`

### Evidence precedence

1. Explicit, validated editor-authored ecological metadata (with provenance).
2. A validated regional ecoregion/community spatial dataset for `communityKey`.
3. Local mapped habitat polygons and their original tags for `habitatKey`.
4. Satellite land-cover classes as coarse corroboration only.
5. DEM, slope/aspect, climate and hydrology as constraints/refiners, not as substitutes for missing community or habitat evidence.

No lower tier should silently overwrite a stronger contradictory source. Conflicts should be reported as unresolved until a precedence rule is explicitly justified.

### Land-use policy

- `wild`: only when a source explicitly supports unmanaged/natural vegetation or the caller is an explicitly designated wild lattice/wild wetland path.
- `managed`: parks, gardens, orchards, residential yards, planted roadside rows and other managed origins.
- `mapped`: OSM or raster mapped vegetation where wild/managed status is not reliable.
- A mapped forest polygon with ambiguous management remains `mapped`, not `wild`.

This preserves the resolver's fail-closed wild-only registry scope.

## Implementation boundary

The implemented provider adapter is a pure validation layer over an injected, preprocessed tile record. It validates provider identity, exact value-to-evidence binding, source identity/version, confidence and source resolution; habitat-specific gates require hydrology, substrate or elevation evidence where applicable. The schema-v2 tile dataset reader resolves one exact integer tile key plus exact `ECO_ID + source feature index`; its verified loader checks the raw artifact SHA-256, sidecar metadata, source fingerprint, canonical record keys/counts and every record's evidence contract. The per-tile cache keeps only structurally valid results. These modules do not inspect coordinates, classify raw OSM/WorldCover/DEM data or create missing evidence.

The implementation may:
- validate already-derived values and provenance;
- return unresolved when required or supplied optional evidence is missing or contradictory;
- expose provenance for diagnostics and later runtime validation.

It must not:
- import into `generator.lua` or alter any spawn path;
- derive community from longitude, climate group, city anchor or a single OSM `forest` label;
- classify all OSM forest as wild;
- invent soil, substrate, flood regime or disturbance data;
- assign species, stock meshes, density or weights;
- alter the three-group diagnostic mix.

## Next work item

Next, establish the missing production data path: select licensed, versioned sources for regional community, local habitat/land cover, land use, terrain, substrate and hydrology; define deterministic source-to-vocabulary mapping, stable feature IDs, confidence calibration, temporal validity and no-data/boundary semantics; then produce a compact offline shard. RESOLVE 2017 is implemented as a regional boundary candidate layer, not a local habitat classifier. The provider adapter can validate the resulting tile records but cannot produce those classifications itself.

No generator/runtime changes are made by this audit.

## Ecoregion source evaluation

The best-supported source for the missing regional layer is the original **RESOLVE Ecoregions 2017** polygon dataset.

Official metadata:
- Global coverage of 846 terrestrial ecoregions, grouped into 14 biomes and 8 realms.
- The source defines ecoregions as regional ecosystems representing distinct biodiversity assemblages; it is an appropriate *regional boundary layer*, not a local vegetation/land-cover map.
- Required attributes are present: `ECO_ID`, `ECO_NAME`, `BIOME_NAME`, `REALM`.
- Licence is CC BY 4.0; attribution and the Dinerstein et al. (2017) BioScience citation must ship with the derived data.
- The ArcGIS FeatureServer exposes polygon geometry in EPSG:4326 and supports JSON, GeoJSON and PBF query formats. The service layer advertises a 2,000-record response limit, above the dataset's 846 ecoregion count.
- Some source geometries are exceptionally complex (the official catalog specifically warns that Rock and Ice features can exceed one million vertices and may be split while retaining ECO_ID).

Recommended source endpoints:
- Google Earth Engine catalogue: https://developers.google.com/earth-engine/datasets/catalog/RESOLVE_ECOREGIONS_2017
- ArcGIS FeatureServer layer: https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/0
- Citation: Dinerstein et al. (2017), *An Ecoregion-Based Approach to Protecting Half the Terrestrial Realm*, BioScience 67(6), 534–545, DOI 10.1093/biosci/bix014.

The ArcGIS FeatureServer is the more practical extraction candidate for a reproducible offline build pipeline: it exposes the source polygons and required fields without requiring the game runtime to contact an external service. Earth Engine is a valid authoritative catalogue view, but it requires Earth Engine access and is not a suitable runtime dependency.

### Runtime packaging recommendation

Do not ship raw global polygons as JSON in the Lua runtime, and do not use a third-party simplified copy as the canonical source. The implemented candidate pipeline keeps source polygons intact as feature records (apart from explicitly recorded 2D picodegree coordinate quantization), retains the original feature indices, writes an EGR1 random-access geometry file, and builds a coarse geographic tile-to-feature candidate index from quantized bounds. It deliberately does not clip or simplify polygons, does not repair invalid topology, and marks source-invalid, quantization-invalid and antimeridian-crossing records non-queryable. Runtime must never query the online FeatureServer.

The production source pipeline must still archive the original source response, metadata, licence and citation; record source and derived hashes; validate all 12 Phase 4 anchors and boundary-adjacent samples against the original source; and keep per-feature identity aligned between the coarse index and EGR1. The GEOS oracle now contains cross-artifact checks and deterministic corpus generation code, but neither artifact generation nor corpus validation has been run in this implementation phase.

A raster may still be useful as an independent local land-cover evidence layer, but it is not substituted for the regional polygon boundary source. The current EGR1 vector geometry is not clipped per tile; the coarse grid only narrows feature candidates. Its artifact size, decoded memory and lookup latency remain unmeasured.

Any third-party simplified derivative is comparison-only. It is not accepted as canonical geometry, and no simplification tolerance is currently applied to EGR1.

### Decision

**Proceed with RESOLVE 2017 as the candidate regional boundary source, subject to extraction and validation.** Do not treat this as approval to map each ecoregion directly to a complete species palette. The existing community registry remains a conservative, partial profile set; unsupported ECO_IDs must remain unresolved until their profiles and local habitat rules are researched.

## Offline source fetcher slice

Added:
- `earthng/build_ecoregions.py`: build-time-only ArcGIS downloader. It obtains the source object IDs, fetches original GeoJSON geometry in bounded batches, retries HTTP/payload 429 responses, validates polygon geometry and source fields, and writes a source file plus a metadata manifest containing attribution, citation, CRS, source version, feature/ID counts and SHA-256.
- `earthng/test_build_ecoregions.py`: offline tests for batching, split features sharing an ECO_ID, 429 retry, metadata/geometry validation, atomic output and the Rock and Ice sentinel.

The script intentionally preserves source geometry without simplification. It does not create a runtime index, import into Lua or alter generation. The game must never call the online service.

### Rock and Ice sentinel

The official dataset's 846 terrestrial ecoregions are accompanied by a separate unclassified Rock and Ice polygon. Its source record uses `ECO_ID = 0`, `ECO_NAME = Rock and Ice`, `BIOME_NAME = N/A`, and may have no realm. This must not be mistaken for a normal ecological community or a registry profile. The source validator therefore permits ID 0 only for that exact sentinel; all other IDs must be positive and have a realm.

The official Earth Engine catalogue identifies the 846 terrestrial ecoregions, 14 biomes, 8 realms and CC BY 4.0 licence. The ArcGIS layer schema exposes the source attributes and polygon geometry. One Earth describes the full map count as 847 when the Rock and Ice sentinel is included.

The source downloader has been added but has not yet been run against the live service. Its output size, exact feature/unique-ID counts, geometry validity and extraction reliability remain to be measured before selecting a runtime tile format.

### Source service schema correction and quality reporting

The live ArcGIS layer schema exposes lowercase source field names such as `eco_id`, `eco_name`, `biome_name`, `realm` and `license` (not the uppercase aliases used in the original downloader draft). The downloader now requests all source fields and normalizes these aliases into stable uppercase canonical keys before validation. Per-feature `LICENSE` is optional because the authoritative dataset-level licence and attribution are recorded in the manifest.

The official service reports **847 source features**. This count includes the separate Rock and Ice sentinel in addition to the 846 terrestrial ecoregions; it is not 847 terrestrial ecoregions.

The build report now measures:
- source feature count and unique ECO_ID count;
- invalid and empty polygon geometries using Shapely;
- total vertices and the largest feature's vertex count;
- WGS84 bounds and exact GeoJSON byte size;
- SHA-256 and source metadata.

A dedicated GitHub Actions workflow, `.github/workflows/resolve-source-audit.yml`, runs this source extraction independently of the long unit-test suite. This avoids turning a live network download into a normal unit test.

The first live extraction (run `49963749101`) failed while reading a large ArcGIS response: the server closed the connection after 25,165,824 bytes while another 55,433,634 bytes were expected. This was an HTTP body truncation (`http.client.IncompleteRead`), not a geometry/schema validation failure. The builder now retries truncated bodies with a short bounded delay and, if retries are exhausted, recursively splits the affected object-ID batch until smaller responses succeed or a single feature still fails. The default batch size is reduced from 25 to 5. Offline tests cover both retry and adaptive split behavior. A fresh live extraction is required before claiming source metrics.

Official service schema and count references:
- https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/0
- https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/getEstimates


## Current implementation boundary

The adapter, schema-v2 offline tile-region dataset reader and bounded cache are now implemented as standalone validation/infrastructure modules. The verified shard-loading API checks a raw-byte SHA-256 against its sidecar, pins the RESOLVE source fingerprint and validates all region records before exposing the reader. They do not sample raw data or classify coordinates. No production tile shard, licensed source-to-vocabulary mapping, or global community/habitat classifier is present. The RESOLVE 2017 EGR1 path supplies a broad regional boundary lookup prototype only; it is not a local land-cover, soil, flood-regime or botanical source. No provider is connected to `generator.lua`, and the existing vegetation selector remains unchanged.

## Adapter contract hardening update

The provider adapter now rejects non-numeric confidence and resolution values rather than coercing numeric strings. Habitat-specific evidence gates cover hydrology for wetland/floodplain/riparian/wadi/vernal-pool, substrate for soil/geology/salinity-bound communities (including fynbos, renosterveld, strandveld, kwongan and selected Mediterranean scrub/woodland), and elevation for montane, subalpine, coastal-mountain and Andean transitions. Any optional dimension supplied by a tile must have matching provenance; evidence without its corresponding value is also rejected.

This reduces malformed and under-specified payloads but does not solve the audit's main finding: no validated global source-to-vocabulary mapping or production tile shard exists. The adapter remains unconnected to the generator and cannot manufacture classifications from available runtime layers.
