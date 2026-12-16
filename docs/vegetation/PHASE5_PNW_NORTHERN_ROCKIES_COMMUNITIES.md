# Phase 5 — Pacific Northwest and Northern Rockies ecological communities

Date: 2026-12-16  
Branch: `feature/earthng-1.3-radar`  
Scope: documentation and evidence review only

## Purpose and evidence boundary

This is the first Phase 5 ecological-community research note. It translates the Phase 4 Seattle, Vancouver and Spokane evidence into conservative community candidates and compares those candidates with the current Phase 3 vegetation asset registry.

The RESOLVE labels and EKG1 samples are location/climate context, not species inventories. The registry's family labels are filename/path-derived hints, not confirmed botanical identities. A candidate community below is therefore a research target, not an approved spawn palette or proof that a matching game model exists.

No Lua, runtime behavior, generator selector, game archive, model, registry record, temporary diagnostic mix or branch history was changed.

## Phase 4 evidence carried forward

| Test point | RESOLVE 2017 ecoregion | EKG1 5x5 climate screen | Caution |
|---|---|---|---|
| Seattle, WA | Puget lowland forests (ECO_ID 364) | Csb / Mediterranean, 25 of 25 | PNW rectangle is true, but current flora world-zone climate gate excludes Mediterranean group. |
| Vancouver, BC | Puget lowland forests (ECO_ID 364) | Cfb / temperate, 25 of 25 | Same RESOLVE ecoregion as Seattle, but a different current climate-gated selector path. |
| Spokane, WA | Northern Rockies conifer forests (ECO_ID 361) | Dsa / temperate, 25 of 25 | Inland/elevational context is not represented by the broad climate-group label alone. |

The 5x5 samples are spatially correlated and use a roughly 1.85 km climate source grid. They are a local sensitivity screen, not 25 independent observations or a terrain model. The offline sampler does not reproduce the generator's 100 m cache-centre selection, map transform, all runtime spawn conditions, land cover or final model choice.

## Ecological community candidates

### A. Maritime coastal rainforest and wet lowland forest

**Candidate context:** coastal and windward lowland sites around the Pacific coast, including parts of the Puget/Georgia Basin region. Do not assign this community from longitude or the PNW rectangle alone.

**Documented canopy candidates:**
- western hemlock — *Tsuga heterophylla*
- Sitka spruce — *Picea sitchensis*
- western redcedar — *Thuja plicata*
- Pacific silver fir — *Abies amabilis* on suitable cool/moist sites
- coastal Douglas-fir — *Pseudotsuga menziesii* var. *menziesii*, with site and successional context

USFS coastal rainforest synthesis describes western hemlock, Sitka spruce and western redcedar as characteristic components, with Pacific silver fir, red alder and coastal Douglas-fir as additional species. USGS USNVC defines a North Pacific Coastal Rainforest macrogroup spanning wet to hypermaritime coastal settings. USDA ecological-site descriptions for the Olympic coast show that even saturated lowland sites have strong hydrology and microsite effects.

**Implication:** this is a moist maritime community, not a generic evergreen-conifer list. Wetland depressions, shoreline stands, leeward sites and upland forests should not be assumed to share one fixed mixture.

### B. Interior dry mixed-conifer forest and ponderosa pine woodland

**Candidate context:** inland/east-of-Cascades settings and suitable lower/middle-elevation dry sites. This is a separate moisture/fire regime from coastal rainforest.

**Documented canopy candidates:**
- ponderosa pine — *Pinus ponderosa*
- western larch — *Larix occidentalis*
- Douglas-fir — *Pseudotsuga menziesii* (interior Rocky Mountain variety may be relevant; exact taxon needs local evidence)
- grand fir — *Abies grandis* on moister sites
- lodgepole pine — *Pinus contorta* on suitable sites
- quaking aspen — *Populus tremuloides* in appropriate disturbance, moisture and stand contexts

USFS PNW-GTR-915 describes interior dry mixed-conifer forests with ponderosa pine and western larch as common early-seral species, Douglas-fir across seral stages, and grand/white fir in later-seral positions. USDA Climate Hubs describes inland Northwest forests as relatively moisture-limited compared with coastal forests and identifies ponderosa pine, lodgepole pine, Douglas-fir, western larch, grand fir and quaking aspen among characteristic trees. USFS FEIS notes ponderosa pine's role in low-elevation savannas, woodlands, forests and some riparian communities.

**Implication:** do not make this a dense, uniformly closed conifer canopy. Open pine woodland/savanna, dry mixed-conifer stands, riparian strips and post-disturbance patches are different structural contexts. Fire regime and moisture are meaningful community dimensions, but this research note does not prescribe fire simulation.

### C. Northern Rockies montane wet mixed-conifer forest

**Candidate context:** moist montane uplands and sheltered sites in the Northern Rockies, distinct from both the maritime coast and dry interior woodland.

**Documented canopy candidates:**
- western hemlock — *Tsuga heterophylla* in the western/northern part of suitable range
- western redcedar — *Thuja plicata* on moist sites
- grand fir — *Abies grandis*
- Douglas-fir — *Pseudotsuga menziesii*
- western white pine — *Pinus monticola*
- western larch — *Larix occidentalis*
- lodgepole pine — *Pinus contorta* as a seral/disturbance-associated component

The Northern Rockies ecosystem descriptions identify western hemlock, western redcedar and grand fir as typical dominants of montane wet mixed-conifer forest, with Douglas-fir, western white pine, lodgepole pine and western larch occurring as seral species. Exact composition depends on site moisture, elevation and disturbance history.

### D. Northern Rockies subalpine spruce-fir forest

**Candidate context:** cooler, higher-elevation sites and upper-montane/subalpine settings. This should not be inferred for all of Spokane's surrounding region from ECO_ID 361.

**Documented canopy candidates:**
- Engelmann spruce — *Picea engelmannii*
- subalpine fir — *Abies lasiocarpa*
- lodgepole pine — *Pinus contorta* in some stands and seral phases
- whitebark pine — *Pinus albicaulis* on suitable upper-subalpine sites
- alpine larch — *Larix lyallii* in appropriate high-elevation settings

USFS Silvics describes Engelmann spruce and subalpine fir as the characteristic spruce-fir association, with composition varying by elevation, exposure and latitude. The Northern Rockies ecosystem synthesis also lists whitebark pine and alpine larch in appropriate subalpine settings.

**Implication:** elevation, aspect, moisture and landform are required context before considering this community. A city-centre coordinate or broad climate group cannot select it reliably.

## Registry coverage and gaps

The Phase 3 registry currently contains 189 records with normalized role `tree`, grouped by path-derived family hints. The relevant available families include:
- Douglas fir: 34 records
- Aspen: 30 records
- Poplar: 3 records
- Juniper: 11 records
- Redwood: 8 records
- Beech: 24 records
- Oak: 26 records

These are inventory counts, not counts of unique botanical species or approved single-tree models. Some records are group/distance/special-placement variants.

### Potentially relevant but not yet ecologically approved

- **Douglas fir:** the registry has a substantial family-hint group, and the known-good temporary diagnostic uses a stock Douglas-fir asset. The family label does not distinguish coastal from interior variety, nor prove each mesh is the same taxon or appropriate for each community.
- **Aspen:** 30 path-derived hints exist, but the shared `trees_library/birch/` folder and `tree_aspen_*` basenames create a documented naming conflict. Do not assign *Populus tremuloides* solely from the filename.
- **Poplar:** three model paths are labelled poplar, but species identity and native-range fit are unresolved.
- **Juniper:** the 11 records are from Small Island/Utah paths and are not evidence of a suitable PNW/Northern Rockies juniper species or community.
- **Redwood:** eight West Coast USA paths carry a generic redwood hint. The registry audit explicitly leaves coast redwood versus giant sequoia unresolved; these should not be used as a generic PNW canopy substitute.
- **Beech and oak:** the family hints are not sufficient to treat them as native dominant canopy for the three test areas. Regional oak woodland is a distinct local community requiring a separate geographic and taxonomic review.

### Major representation gaps

No tree-family group in the current 189-tree registry is explicitly identified by its path/family hint as western hemlock, Sitka spruce, western redcedar, Pacific silver fir, ponderosa pine, western larch, grand fir, Engelmann spruce, subalpine fir, western white pine or whitebark pine.

This means the ecological literature describes several important regional species that are not currently represented as clearly named registry families. It does **not** prove that no visually suitable proxy exists among generic/unclassified meshes or in optional external packs. Such proxies require visual inspection and source/asset verification before they can be proposed.

## Conservative Phase 5 design findings

1. Keep at least three distinct candidate community contexts: maritime coastal/wet lowland, inland dry mixed-conifer/ponderosa woodland, and Northern Rockies montane-to-subalpine forest.
2. Do not use the single Seattle/Vancouver ECO_ID to imply identical climate or identical selector outcome. The existing EKG1 samples already show Csb vs Cfb.
3. Do not infer subalpine vegetation from Spokane's ECO_ID or Dsa class. The city point is not an elevation/terrain sample.
4. Treat Douglas-fir as a potentially useful shared component, not a complete regional palette or a proven variety-specific asset.
5. Keep aspen/poplar, wetland/riparian trees, shrubs, groundcover, deadwood and planted/urban trees as separate review categories.
6. Do not fill missing native species with visually convenient but ecologically unsupported assets. Record an explicit proxy gap instead.
7. Before a resolver proposal, obtain exact in-game coordinate samples for multiple coastal, leeward/interior, lowland, riparian and elevation contexts; inspect available meshes visually; and verify Flora Pack-present/absent asset availability.

## Sources

1. US Forest Service, *Ecological Silviculture for North American Pacific Coastal Temperate Rainforests* (2024): https://www.fs.usda.gov/rm/pubs_journals/2024/rmrs_2024_crotteau_j001.pdf
2. USGS, USNVC Hierarchy Explorer, North Pacific Coastal Rainforest Macrogroup: https://data.usgs.gov/usnvc-explorer/unitDetails/835948
3. USDA NRCS, Olympic Peninsula coastal ecological-site description F004AA004WA: https://edit.sc.egov.usda.gov/catalogs/esd/004A/F004AA004WA
4. US Forest Service, PNW-GTR-915, *Dry Mixed-Conifer Forests of the Interior Pacific Northwest*: https://www.fs.usda.gov/pnw/pubs/pnw_gtr915.pdf
5. USDA Climate Hubs, *Northwest Forests and Woodlands*: https://www.climatehubs.usda.gov/hubs/northwest/topic/northwest-forests-and-woodlands
6. US Forest Service FEIS, *Ponderosa Pine*: https://research.fs.usda.gov/feis/species-reviews/pinponp
7. Northern Rockies Fire Science Network, *Northern Rockies Ecosystem Types and Descriptions*: https://www.nrfirescience.org/sites/default/files/documents/EcosystemDescriptions.pdf
8. US Forest Service, *Silvics of North America*: *Engelmann spruce* https://research.fs.usda.gov/silvics/engelmann-spruce and *Subalpine fir* https://research.fs.usda.gov/silvics/subalpine-fir

## Status

Phase 5 research note only. No ecological assignments were written into the registry. No runtime, Lua, assets or diagnostic behavior was changed. The note does not authorize Phase 6 integration design or Phase 7 implementation; those remain separate steps requiring explicit approval.
