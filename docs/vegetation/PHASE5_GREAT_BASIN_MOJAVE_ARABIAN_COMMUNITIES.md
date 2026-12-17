# Phase 5 — Great Basin, Mojave and Arabian arid communities

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: ecological research, candidate community design and registry cross-check only

## Purpose and evidence boundary

This note develops three separate arid-community candidates from the Phase 4 Reno, Las Vegas and Riyadh test points. They share the broad RESOLVE deserts/xeric-shrublands biome, but they are not one interchangeable desert flora.

The RESOLVE point result is an ecoregion reference, not a species-range layer. EKG1 is a climate screen, not a vegetation map. Botanical sources describe regional communities, while the Phase 3 registry currently provides path-derived visual-family hints rather than confirmed taxonomy. No species below is approved as a game asset assignment.

No Lua, generator rule, runtime selector, model, archive, registry record, diagnostic mix or branch history was changed.

## Phase 4 evidence carried forward

| Test point | RESOLVE 2017 result | EKG1 5x5 neighbourhood | Current selector implication |
|---|---|---|---|
| Reno, Nevada | Great Basin shrub steppe, ECO_ID 430; Nearctic; Deserts & Xeric Shrublands | BSk 18/25; Csa 7/25 | Western steppe path; generic desert shrub and basin ground cover; no ecoregion-specific species resolver |
| Las Vegas, Nevada | Mojave desert, ECO_ID 433; Nearctic; Deserts & Xeric Shrublands | BWh 25/25 | Hot-desert path; hot desert shrub and desert ground cover; broad latitude-based palm eligibility |
| Riyadh, Saudi Arabia | Arabian desert, ECO_ID 809; Palearctic; Deserts & Xeric Shrublands | BWh 25/25 | Eastern desert path if the Flora Pack availability gate passes, otherwise stock desert sets; broad fan-palm eligibility in settled contexts |

The 5x5 neighbourhoods are spatially correlated and do not resolve soil, elevation, landform, water availability or land use. Reno's mixed BSk/Csa sample is especially important: a single centre class should not be treated as a definitive local vegetation description. The climate sampler also does not reproduce every runtime cache-centre and spawn-path detail.

## Candidate community profiles

### GB-SAGE — Great Basin sagebrush steppe and shrubland

**Context:** basin floors, benches and lower slopes with semi-arid to arid moisture regimes. Keep salt-desert basins and montane woodland as separate habitat profiles.

**Documented structural composition:**
- Dominant shrub layer: big sagebrush complex (*Artemisia tridentata* and locally other *Artemisia* taxa), with bitterbrush (*Purshia tridentata*) and rabbitbrush associates depending on soils and elevation.
- Herbaceous layer: perennial bunchgrasses such as bluebunch wheatgrass (*Pseudoroegneria spicata*), Indian ricegrass (*Achnatherum hymenoides*) and other locally appropriate grasses.
- Tree cover: absent or sparse across much sagebrush-steppe. Do not turn the basin into a continuous juniper forest.

**Separate subprofiles requiring habitat evidence:**
- Salt-desert shrub on saline/alkaline basin soils: shadscale (*Atriplex confertifolia*), greasewood (*Sarcobatus vermiculatus*) and salt-tolerant grasses.
- Great Basin pinyon-juniper woodland on suitable dry mountain ranges and foothills: singleleaf pinyon (*Pinus monophylla*) and Utah juniper (*Juniperus osteosperma*), with sagebrush and bunchgrass understory.
- Montane sagebrush and mountain shrub communities at higher elevations.

**Asset implications:** the registry has a path-derived juniper family group and a known Utah juniper candidate set, but the reviewed material does not prove that the meshes depict *Juniperus osteosperma*. No confirmed sagebrush, bitterbrush, shadscale, greasewood, singleleaf pinyon or native bunchgrass species match were identified in the Phase 5 asset cross-checks so far. Generic bush and dry-grass meshes are silhouette-only candidates.

### MOJ-CREOSOTE — Mojave creosote-bursage scrub

**Context:** lower and middle elevation desert basins, alluvial fans and bajadas. Soil texture, salinity, elevation and water flow create meaningful local differences.

**Documented structural composition:**
- Widely spaced creosote bush (*Larrea tridentata*) and white bursage (*Ambrosia dumosa*) form a major low-desert scrub association.
- Other possible associates include saltbushes (*Atriplex* spp.), range ratany (*Krameria* spp.), desert thorn (*Lycium* spp.), Mormon tea (*Ephedra* spp.), yuccas and cacti.
- Saltbush/alkali communities belong on suitable saline basin floors, not indiscriminately across every desert surface.
- Joshua tree woodland is a distinct elevation- and geography-dependent community, not a generic Mojave tree layer.
- Higher mountain slopes can transition to pinyon-juniper and, at the highest elevations, other montane conifers.

**Asset implications:** the current reviewed registry/shortlist does not establish a creosote, bursage, Joshua tree, saltbush or cactus asset identity. Generic shrubs may approximate low scrub structure only after visual review. Utah juniper must not be used as a blanket Mojave canopy proxy; pinyon-juniper is a higher-slope habitat, not the default valley-floor vegetation.

### ARAB-DRY — Arabian gravel desert, wadis and sand desert

**Context:** Riyadh is a useful central Arabian reference point, but ECO_ID 809 is not a complete Saudi Arabia vegetation map. Gravel plains, rocky escarpments, sandy deserts, wadis, oases and irrigated urban planting must remain separate.

**Documented structural composition:**
- Gravel/rock desert: sparse xeromorphic dwarf shrubs and widely separated woody plants, with large areas of bare substrate.
- Wadi corridors and run-on sites: locally denser trees/shrubs, including *Vachellia* species, *Tamarix* and other groundwater/runoff-dependent plants. These should be selected from drainage context, not simply from the BWh climate group.
- Sand dunes: sparse psammophilous shrubs such as *Calligonum* and *Haloxylon* species, with ephemeral grasses/herbs after rain.
- Ground layer: perennial desert grasses such as *Panicum turgidum* and *Stipagrostis* species may become more visible following rainfall; this is not a permanent lush turf layer.
- Montane and southwestern Arabian woodlands are separate regional systems and should not be inferred from Riyadh.

**Planted/managed exception:** date palm (*Phoenix dactylifera*) is a culturally and agriculturally important cultivated oasis/urban tree, but its presence in a city or irrigated settlement does not justify placing it as a generic wild desert canopy species. Keep planted date palms in an explicit managed/oasis policy. The existing generic fan-palm rule is not a valid native-range substitute.

**Asset implications:** the reviewed stock shortlist has no confirmed *Vachellia*, *Tamarix*, *Calligonum*, *Haloxylon* or *Panicum turgidum* identity. Generic shrubs and grass candidates are only structural proxies. A fan-palm model, if technically available, is not a date-palm identity and must not be relabelled as one.

## Cross-region design findings

1. **Do not collapse the three points into one desert palette.** RESOLVE identifies three distinct ecoregions/biogeographic contexts, and authoritative vegetation sources describe different dominant structures.
2. **Climate is a filter, not a resolver.** Reno and Las Vegas differ in the 5x5 climate screen (mixed BSk/Csa versus uniform BWh), while Riyadh shares BWh with Las Vegas but not its species pool.
3. **Habitat/landform must control woody density.** Great Basin sagebrush-steppe is often shrub-dominated with open sightlines; Mojave scrub is widely spaced low shrubland with distinct Joshua-tree and mountain transitions; Arabian woody plants are strongly concentrated in wadis, run-on sites and some dune/rock habitats.
4. **Separate wild and planted palms.** The current palm boolean is climate/latitude eligibility, not species-range validation. Date palm, fan palm and coconut are not interchangeable visual labels.
5. **Keep ground layer independent.** Desert grasses, ephemeral annuals, salt-tolerant vegetation and bare ground should not be represented by one continuous generic lawn/grass-cover definition.
6. **Avoid unsupported proxy promotion.** A generic bush or juniper mesh may help represent broad structure after visual inspection, but cannot be assigned a specific native species based on filename or convenience.
7. **Reno needs more spatial context.** Its 18/25 BSk and 7/25 Csa neighbourhood split warrants additional points and terrain/elevation checks before defining a stable boundary rule.

## Current registry coverage and evidence gaps

The Phase 3 registry has 492 deduplicated model records; 189 are tree-role records. Existing reviews identify a path-derived juniper group and generic shrub/grass candidates, but they do not establish taxonomic identity or ecological fit.

| Required ecological form | Current evidence from reviewed registry/audits | Status |
|---|---|---|
| Utah juniper-like conifer form | Utah juniper path family and resolved forest references; static geometry validation passed | Candidate only; species identity, visual form and regional fit unverified |
| Great Basin sagebrush / bitterbrush | No explicitly identified matching family in reviewed shortlist | Coverage gap |
| Singleleaf pinyon | No explicitly identified matching family in reviewed shortlist | Coverage gap |
| Creosote bush / white bursage | No explicitly identified matching family in reviewed shortlist | Coverage gap |
| Joshua tree / Mojave yucca / cacti | No confirmed matching family in reviewed shortlist | Coverage gap |
| Arabian acacia / tamarisk / ghaf | No confirmed matching family in reviewed shortlist | Coverage gap |
| Saltbush / halophyte scrub | No confirmed matching family in reviewed shortlist | Coverage gap |
| Desert perennial grasses and ephemeral herbs | Generic green/dry grass candidates exist; no species-level identity | Structural proxy only |
| Date palm | Palm assets exist in the wider inventory, but a fan-palm or coconut model is not a date-palm match | Managed-planting identity gap |

The Phase 2 word `verified` refers only to static DAE geometry/index checks. It does not imply visual, material, scale, LOD, performance, ecological or in-game approval.

## Recommended next evidence

1. Inspect the exact juniper, generic bush, dry-grass and palm models in BeamNG/model viewer and record neutral-background screenshots with scale references.
2. Review the Phase 3 registry and complete asset inventory specifically for arid shrub morphotypes, succulent/yucca/cactus forms, salt-tolerant groundcover and desert deadwood; do not rely on filename search alone.
3. Add several RESOLVE and EKG1 sample points across Reno's basin/mountain transition and around Las Vegas's elevation gradient before drawing region boundaries.
4. Add habitat/landform inputs for saline playa, alluvial fan, rocky slope, dune, wadi, riparian corridor, oasis/irrigated settlement and montane woodland.
5. Verify botanical range sources and species-level identity before adding ecological metadata to registry records.
6. Keep the current diagnostic mix unchanged while this research proceeds.

## Sources

### Great Basin
- USGS National Vegetation Classification, Great Basin-Intermountain Shrub Steppe & Desert Shrubland Macrogroup: https://data.usgs.gov/usnvc-explorer/unitDetails/860636
- US Forest Service, *The ecology, history, ecohydrology, and management of pinyon and juniper woodlands in the Great Basin and Northern Colorado Plateau*: https://www.fs.usda.gov/rm/pubs_series/rmrs/gtr/rmrs_gtr403.pdf
- USDA NRCS ecological site, Utah juniper–singleleaf pinyon upland shallow loam: https://edit.sc.egov.usda.gov/catalogs/esd/028A/R028AY324UT

### Mojave
- US Fish & Wildlife Service, *Life Zones in the Mojave Desert*: https://www.fws.gov/story/life-zones-mojave-desert
- US National Park Service, Mojave National Preserve natural features and ecosystems: https://www.nps.gov/moja/learn/nature/naturalfeaturesandecosystems.htm
- USGS, *Desert biogeography: Mojave*: https://www.usgs.gov/publications/desert-biogeography-mojave
- US Bureau of Land Management, *Mojave Desert Native Plants*: https://www.blm.gov/programs/native-plant-communities/native-plant-and-seed-material-development/ecoregional-programs/mojave-desert-native-plant-guide

### Arabian Peninsula
- UNESCO World Heritage Centre, ‘Uruq Bani Ma’arid flora description: https://whc.unesco.org/document/195135
- Convention on Biological Diversity, Saudi Arabia protected-area country dossier and terrestrial ecoregion table: https://www.cbd.int/pa/doc/dossiers/saudi-arabia-abt11-country-dossier2021.pdf
- Review, *Biogeography and Conservation in the Arabian Peninsula: A Present Perspective*: https://pmc.ncbi.nlm.nih.gov/articles/PMC11313995/
- One Earth / UNEP-WCMC, Arabian Desert ecoregion profile: https://stage.oneearth.org/ecoregions/arabian-desert/

## Status

Phase 5 documentation and research only. No ecological metadata was written into the registry; no model was visually or in-game approved; no Lua, generator, biome, flora, turf, detail, world, climate data, asset, archive, runtime selector or diagnostic mix was changed. Phase 6 integration design and separate explicit approval remain prerequisites before Phase 7 implementation.
