# Phase 5 — Southwest Australia, Cape Floristic Region and Chilean Matorral

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: ecological research, candidate community design and existing registry cross-check only

## Purpose and evidence boundary

This note compares three southern-hemisphere regions that can be grouped under a broad Mediterranean-climate label but have distinct biogeographic histories, soils, vegetation structures and native floras:

- Southwest Australia, including jarrah-marri forests, kwongan heathlands, mallee and inland woodlands;
- the Cape Floristic Region, including fynbos, renosterveld, strandveld, succulent Karoo transitions and fire-protected forest pockets;
- central Chile, including sclerophyllous forest, matorral, espinal and drier/open mountain-slope communities.

RESOLVE ecoregions and EKG1 samples are geographic/climate context, not species inventories. Literature-derived taxa below are ecological research candidates, not approved game assets. The Phase 3 registry uses path-derived family hints and static asset checks; neither establishes botanical identity or visual suitability.

No Lua, generator rule, runtime selector, model, archive, registry record, diagnostic mix or branch history was changed.

## Phase 4 evidence carried forward

| Test point | RESOLVE 2017 ecoregion context | EKG1 5x5 neighbourhood | Current selector crosswalk |
|---|---|---|---|
| Perth, Western Australia | Southwest Australia woodlands; Mediterranean Forests, Woodlands & Scrub; Australasia | Csa / Mediterranean, 25 of 25 | The Australia geographic flag selects eucalyptus only for non-needle, lowland Mediterranean or temperate canopy candidates after the 2026-12-17 climate guard. Shrubs and turf remain generic; exact local communities are unresolved. |
| Cape Town, South Africa | Renosterveld shrubland; Mediterranean Forests, Woodlands & Scrub; Afrotropic | Csb / Mediterranean, 25 of 25 | Generic Mediterranean path when its Flora Pack gate passes; no Cape Floristic Region community key. |
| Santiago, Chile | Chilean Matorral; Mediterranean Forests, Woodlands & Scrub; Neotropic | BSk / steppe 18 of 25; Csa / Mediterranean 7 of 25 | `west=true`; Csb/Csa would follow western Mediterranean sets while BSk follows western steppe logic. The exact in-game climate binary must be sampled before interpreting this branch. |

The EKG1 samples are spatially correlated, not 25 independent climate observations. They do not resolve soil, local hydrology, terrain, land cover, fire history or runtime spawn cache-centre behavior. Santiago is a mixed-class neighbourhood and a previously documented public-source disagreement case; no single public city climate label should be promoted to the runtime truth.

## Candidate community profiles

# A. Southwest Australia

Southwest Australia is not a single eucalyptus forest. Rainfall, soil texture and fertility, coastal exposure, landform and disturbance produce several sharply different vegetation structures.

### SWA-JM — Jarrah-marri forest and woodland

**Context:** wetter southwestern forest belt, including suitable lateritic uplands and forested landscapes around the southwest.

**Canopy candidates:**
- jarrah (*Eucalyptus marginata*);
- marri (*Corymbia calophylla*);
- karri (*Eucalyptus diversicolor*) in the wetter Warren-region settings, not as a generic Perth-area tree;
- locally associated banksias and other woody species in the understory.

**Structure:** open forest to woodland, with canopy height and density varying strongly by rainfall and site. Karri tall forest is a distinct high-rainfall expression and should not be used as a generic substitute for jarrah-marri woodland.

**Asset implications:** the registry/inventory review identifies a generic `eucalyptus_tall` candidate and radiata pine candidates, but no confirmed jarrah, marri or karri identity. A generic eucalyptus mesh is a silhouette candidate only. Radiata pine is a managed/introduced planting candidate, not a native default.

### SWA-KW — Kwongan heathland and shrubland

**Context:** sandy, nutrient-poor coastal plains and uplands, including parts of the Swan Coastal Plain and Geraldton Sandplains.

**Structural components:**
- diverse low shrubs and heath-forming species, including Proteaceae (banksias, grevilleas, dryandras), Myrtaceae, Fabaceae and Asteraceae;
- scattered taller shrubs and occasional small trees depending on local soils and groundwater;
- restioid/sedge-like forms and seasonal herbaceous elements in some communities.

**Structure:** species-rich shrubland/heath, often with low or discontinuous woody cover. It is not a generic chaparral clone: the plant forms, floristic families and soil relationships are distinct.

**Asset implications:** generic shrub/bush meshes may provide only broad height/cover structure after visual inspection. No reviewed asset family is confirmed as Banksia, Hakea, Grevillea or a kwongan restioid. The absence of a confirmed family in the current shortlist is an explicit representation gap, not proof no possible proxy exists elsewhere in the full inventory.

### SWA-MAL — Mallee woodland and shrubland

**Context:** drier inland and southern parts of the southwest, with local variation by rainfall, soil and landscape position.

**Structural components:**
- multi-stemmed mallee eucalypts with lignotubers and low branching architecture;
- shrub understory with Proteaceae, Myrtaceae, Acacia and other sclerophyllous groups;
- increasingly open and xeric understory toward the arid interior, with hummock grasses in some transitions.

**Structure:** low, multi-stemmed eucalypt woodland/shrubland rather than tall single-trunk forest. Mallee, muruk and ma​​alok are not interchangeable terms: their dominant eucalypt growth forms and regional distributions differ.

**Asset implications:** the generic tall eucalyptus model is not a demonstrated mallee match. The current reviewed inventory does not establish a multi-stem mallee model or Triodia hummock-grass asset. Do not solve this with a dense placement of tall eucalyptus.

### SWA-SALT — Salt-lake and saline woodland transition

**Context:** salt lakes, saline flats and their margins, including the Great Western Woodlands / Coolgardie transition.

**Structure:** open, patchy woodland and shrubland with salt-tolerant species and extensive exposed saline substrate. Species and density vary with salinity and inundation frequency.

**Asset implications:** the reviewed shortlist has no confirmed halophyte/saltbush community asset. Generic green turf is not an acceptable default for saline flats; bare ground and low sparse cover are important structural features.

### Southwest Australia design findings

1. Preserve jarrah-marri forest, karri tall forest, kwongan heath, mallee woodland and saline woodland as separate candidate profiles.
2. The Australia canopy proxy is directionally useful but incomplete: it is now climate/elevation constrained, but it does not resolve shrub and groundcover composition, and its generic eucalyptus label is not species-level evidence.
3. Do not use a single tall eucalyptus model to represent mallee, kwongan, jarrah forest and karri forest.
4. Treat radiata pine as managed/introduced where appropriate, not as a native Southwest Australia canopy default.
5. Soil fertility and texture are major ecological selectors. A future resolver needs at least broad soil/landform context or conservative habitat proxies, not climate alone.

## B. Cape Floristic Region

The Cape Floristic Region is not synonymous with fynbos alone. Fynbos and renosterveld are major vegetation groups, but the wider region also contains strandveld, forest pockets, thicket, wetlands and succulent Karoo transitions.

### CFR-FYN — Fynbos heathland

**Context:** predominantly nutrient-poor, well-leached sandstone-derived soils, with vegetation varying by rainfall, altitude, exposure and coastal distance.

**Characteristic structural elements:**
- proteoid shrubs, including diverse Proteaceae;
- ericoid small-leaved shrubs, including Ericaceae and structurally similar families;
- restioid forms (Restionaceae), which can replace conventional grass-dominated ground layers;
- geophytes and seasonal flowering herbs, including many Iridaceae and Orchidaceae.

**Structure:** shrubland/heathland with low tree abundance, often dense but with strong local variation in shrub height and cover. Fynbos fire ecology is important, but this research note does not prescribe fire simulation or a fixed post-fire state.

**Asset implications:** the reviewed registry shortlist does not establish Protea, Erica, restio or Cape geophyte model identities. Generic bushes cannot reproduce the distinctive restioid and proteoid structure by assumption. Record a major representation gap.

### CFR-REN — Renosterveld shrubland and grass-rich mosaic

**Context:** commonly associated with finer-grained, relatively fertile shale-derived soils, with rainfall and local soil conditions separating renosterveld from fynbos.

**Candidate components:**
- renosterbos (*Dicerothamnus rhinocerotis*) and other Asteraceae shrubs;
- grasses and seasonal herbs;
- geophytes, including Iridaceae;
- local shrubs from Fabaceae and other families.

**Structure:** variable shrubland/grassland mosaic. Continuous grazing and land conversion have altered many present-day remnants; a modern shrub-dominated appearance should not be treated as proof of the original vegetation state.

**Asset implications:** no confirmed renosterbos, native Cape grass or geophyte assets were identified in the reviewed shortlist. Generic grass and shrub meshes are structural candidates only and should not be given Cape species labels.

### CFR-STRAND — Coastal strandveld and dune scrub

**Context:** coastal sands and dune systems, including areas with different soil chemistry and exposure from inland sandstone fynbos.

**Structure:** low to medium-height woody shrub cover, with salt/wind exposure and sandy substrate shaping plant form. This profile should not be merged into inland fynbos or renosterveld.

**Asset implications:** no confirmed Cape strandveld shrub or coastal succulent family was identified in the reviewed candidate set. Generic shrub proxies require visual inspection.

### CFR-SK — Succulent Karoo transition

**Context:** drier northern and inland edges of the wider Cape region where rainfall is lower and succulent-rich shrubland becomes more important.

**Structure:** low succulent shrubs and geophytes, with sparse cover and substantial exposed ground in many sites. It is not simply dry fynbos with fewer trees.

**Asset implications:** no confirmed Aizoaceae-rich succulent scrub or relevant succulent asset identity was found in the reviewed shortlist. Treat this as a separate gap.

### CFR-FOREST — Fire-protected indigenous forest pockets

**Context:** sheltered gorges, moist ravines and deeper soils where fire exposure is lower.

**Structure:** locally denser evergreen tree cover, very different from the surrounding open fynbos matrix. Forest pockets should be constrained by terrain and moisture rather than spread across the Cape region.

**Asset implications:** no Cape indigenous forest tree palette has been established from the reviewed inventory. Generic broadleaf meshes are not approved species proxies.

### Cape Floristic design findings

1. Fynbos, renosterveld, strandveld, succulent Karoo and forest pockets must remain distinct.
2. Soil is a first-order separator: nutrient-poor sandstone supports much fynbos; finer, more fertile shale-derived soils commonly support renosterveld.
3. The Cape region has high floristic richness and endemism; generic Mediterranean chaparral is not an ecologically defensible substitute.
4. Restioid, geophyte and succulent ground layers are essential structural categories, not decorative details.
5. Fire ecology matters to long-term vegetation dynamics, but do not add fire-state logic until the broader vegetation model and evidence support it.

## C. Central Chile

Central Chilean vegetation spans open espinal, evergreen sclerophyllous forest, shrub-dominated matorral, xeric north-facing slopes, moister south-facing slopes and higher-elevation transitions. The 25-cell EKG1 neighbourhood around Santiago is mixed BSk/Csa, so the exact game climate class and terrain context must be checked before using it as a branch condition.

### CHL-SCL — Sclerophyllous evergreen woodland and forest

**Context:** central Chilean lowlands and foothills with sufficient moisture, including sheltered and south-facing slopes.

**Canopy candidates documented in regional sources:**
- peumo (*Cryptocarya alba*);
- boldo (*Peumus boldus*);
- litre (*Lithraea caustica*);
- quillay (*Quillaja saponaria*);
- belloto del norte (*Beilschmiedia miersii*) in its appropriate range;
- patagua (*Crinodendron patagua*) in suitable moist sites.

**Structure:** evergreen, hard-leaved woodland to relatively closed forest. Moister and sheltered sites can support taller, denser canopy; dry exposed slopes are more open and shrub-dominated.

**Asset implications:** no reviewed registry family confirms these Chilean species. Generic oak, beech or eucalyptus meshes must not be assigned these names. Radiata pine is not a native sclerophyllous forest substitute.

### CHL-MAT — Mediterranean matorral and open scrub

**Context:** dry slopes and disturbed/open sites across the central Chilean Mediterranean zone, with strong aspect and elevation effects.

**Candidate components:**
- mixed evergreen and deciduous shrubs;
- drought-adapted sclerophyllous shrubs and low trees;
- cacti and bromeliads on some dry, sunny north-facing slopes;
- denser woody cover on cooler/shadier south-facing slopes.

**Structure:** variable shrubland, from open scrub to dense low woodland. Do not force a uniform tree canopy across the matorral belt.

**Asset implications:** no confirmed Chilean cactus, bromeliad or native shrub model family was identified in the reviewed shortlist. Generic shrubs are only structural candidates.

### CHL-ESP — Espinal and open thorn woodland/savanna

**Context:** flatter central valley settings and suitable dry alluvial/foothill sites.

**Characteristic tree:** espino (*Vachellia caven*, historically *Acacia caven*).

**Associated structure:** open thorn woodland/savanna with grasses and shrubs such as *Baccharis* and *Schinus* species; local presence of quillay and cactus forms may occur according to site conditions.

**Structure:** widely spaced small trees with an open herbaceous layer. This is not equivalent to closed evergreen sclerophyllous forest.

**Asset implications:** no verified espino/acacia tree or matching Chilean grass layer is established by the current reviewed registry. A generic acacia-like silhouette, if found, would remain a proxy pending botanical and visual review.

### CHL-ALT — Andean and coastal mountain transitions

**Context:** elevation, aspect and slope create transitions above the lowland matorral. Higher slopes can include deciduous Nothofagus communities and high-elevation shrub formations; these are not the default Santiago valley vegetation.

**Structure:** elevation-dependent mosaics of shrubland, woodland and deciduous forest. The exact boundary is local and should not be inferred from the city-centre coordinate.

**Asset implications:** the registry's generic beech hint does not establish a Chilean Nothofagus species or suitable Andean range. Keep it unassigned until the exact mesh and botanical identity are checked.

### Santiago climate and selector caution

- The EKG1 neighbourhood is BSk in 18 of 25 samples and Csa in 7 of 25.
- Existing static crosswalk notes that public city references disagree and that the generated in-game climate binary was not available in the repository snapshot.
- If the exact runtime sample is BSk, current selector logic can route Santiago into western steppe sets; if Csa/Csb, it can route into broad western Mediterranean sets.
- Neither branch identifies Chilean matorral, espinal or sclerophyllous forest.
- The next validation must inspect the exact runtime climate binary at the relevant cache-centre coordinates and several nearby terrain/elevation contexts. Do not choose the desired ecological result and then reinterpret climate to fit it.

## Cross-region registry and asset implications

The Phase 3 registry contains 492 deduplicated model records. Prior asset reviews identify generic eucalyptus, radiata pine, oak, poplar, juniper, bush and grass candidates, but those path hints do not establish native identity in these three regions.

| Ecological form | Existing reviewed evidence | Conservative status |
|---|---|---|
| Generic eucalyptus | `eucalyptus_tall` candidate with static geometry/index checks passed | Structural candidate only; not jarrah, marri, karri or mallee identity |
| Radiata pine | West Coast USA radiata pine variants with resolved forest-definition references and static checks | Managed/introduced candidate in relevant contexts; not native regional default |
| Generic shrubs/bushes | `generibush` / `generibush_small` candidates | Visual proxy only; cannot stand in for Proteaceae, fynbos, renosterveld or Chilean matorral species by label |
| Generic grasses | Green/dry grass candidates; static checks passed | Broad ground-layer proxy only; not restio, native Cape grass, kwongan grass or Chilean grass identity |
| Generic oak / beech | Path-derived families and static validation records | No demonstrated match for Chilean sclerophyllous taxa or Cape forest species |
| Palm | Wider inventory contains palm assets | No basis to place as a wild default in these communities; cultivated/managed status and exact species identity must be explicit |
| Cape Proteaceae / restioids / geophytes | No confirmed match in reviewed shortlist | Major representation gap |
| Kwongan Proteaceae / mallee eucalypts / Triodia | No confirmed match in reviewed shortlist | Major representation gap |
| Chilean espino / cacti / bromeliads / sclerophyllous taxa | No confirmed match in reviewed shortlist | Major representation gap |

Static `verified` means the DAE geometry/index checks passed. It does not establish rendered appearance, material resolution, scale, LOD, placement suitability, performance, taxonomy or ecological approval.

## Cross-region design findings

1. **One Mediterranean climate group must not produce one global species palette.** The three regions belong to different biogeographic realms and have distinct evolutionary floras.
2. **Perth's existing eucalyptus branch is only a partial override.** It does not resolve understory, heathland, mallee growth form, soil or planted-vs-native distinctions.
3. **Cape fynbos and renosterveld are not interchangeable.** Their soil affinities and structural components differ; the wider Cape region also includes strandveld, succulent Karoo and forest pockets.
4. **Santiago requires exact runtime climate inspection.** Its neighbourhood mix is a real sensitivity signal, not a reason to hard-code either BSk or Csa.
5. **Landform and aspect matter.** Chilean north/south slope contrasts, Cape sandstone/shale soils and Australian coastal/inland transitions cannot be represented by climate class alone.
6. **Groundcover is a first-class ecological layer.** Restios, geophytes, succulents, hummock grasses, seasonal herbs and exposed substrate are not all generic lawn.
7. **Do not relabel visual proxies as native species.** Keep taxonomy, visual role, ecological suitability and runtime availability as separate evidence fields.
8. **Managed planting must remain separate.** Radiata pine, urban eucalyptus, palms and ornamental plantings must not silently enter native community pools.

## Recommended next evidence

1. Inspect the exact `eucalyptus_tall`, radiata pine, generic bush, grass and palm models in BeamNG/model viewer, with neutral-background screenshots and scale references.
2. Extend the asset inventory review for mallee multi-stem forms, Proteaceae-like shrub morphotypes, restioid grasses, Cape succulents/geophytes, Chilean thorn trees and cacti. Use visual morphology and material bindings, not filenames alone.
3. Obtain exact in-game climate binary samples for Santiago at the generator's actual cache-centre coordinates, plus nearby points across the BSk/Csa neighbourhood.
4. Add terrain/elevation/aspect and broad soil/landform context to the candidate evidence matrix before any region-boundary proposal.
5. Keep natural communities, managed plantations, urban trees and cultivated palms as separate policies.
6. Preserve the current diagnostic mix. Do not edit `generator.lua`, `static()`, selectors, spawn weights or registry ecological assignments during this research stage.

## Sources

### Southwest Australia
- Gondwanan perspective on restoring ecological integrity in southwestern Australia; includes jarrah, marri, karri, kwongan, mallee and landscape examples: https://onlinelibrary.wiley.com/doi/10.1111/rec.12372
- Composition and ecological drivers of kwongan scrub and woodlands on the Swan Coastal Plain: https://onlinelibrary.wiley.com/doi/10.1111/aec.12759
- Mallee, muruk/muert and maalok vegetation of southern Australia; growth forms, lignotubers and regional differences: https://www.cambridge.org/core/books/abs/australian-vegetation/mallee-woodlands-and-shrublands-the-mallee-murukmuert-and-maalok-vegetation-of-southern-australia/6E375892FC7135E74B8B3E91D05AFCE9

### Cape Floristic Region
- SANBI PlantZAfrica, Fynbos Biome; distinction among Fynbos, Renosterveld and wider Cape Floristic Region vegetation: https://pza.sanbi.org/vegetation/fynbos-biome
- UNEP-WCMC World Heritage Datasheet, Cape Floral Region Protected Areas; fynbos structural components, soils, forest pockets and succulent Karoo: https://world-heritage-datasheets.unep-wcmc.org/datasheet/output/site/cape-floral-region-protected-areas/
- City of Cape Town, Our Floral Kingdom; regional vegetation groups and biodiversity context: https://www.capetown.gov.za/local-and-communities/nature-and-the-community/our-natural-city/our-floral-kingdom/

### Chile
- Royal Botanic Garden Edinburgh, The Endemic Plants of Chile — Mountain matorral and sclerophyllous forest: https://chileanendemics.rbge.org.uk/habitats/matorral-sclerophyllous-forest
- South-central Chile fire and vegetation study; evergreen matorral, sclerophyllous woodland and espinal structure: https://pmc.ncbi.nlm.nih.gov/articles/PMC6104937/
- Chilean Ministry of Environment vegetation-floor service; national categories include sclerophyllous, thorn and desert matorral: https://arcgis.mma.gob.cl/server/rest/services/SIMBIO/SIMBIO_ECOS_TERRESTRES/MapServer/0

## Status

Phase 5 documentation and research only. No ecological metadata was written into the registry; no model was visually or in-game approved; no Lua, generator, biome, flora, turf, detail, world, climate data, asset, archive, runtime selector or diagnostic mix was changed. Phase 6 integration design and separate explicit approval remain prerequisites before Phase 7.


## Australia selector correction (2026-12-17)

The old `p.australia` branch ran before climate-group selection. Because the geographic bounds include tropical northern Australia and arid interior areas, it could force eucalyptus into desert, steppe, savanna and rainforest canopy candidates. The branch now applies only to non-needle canopy candidates in temperate climates or below the existing conifer/elevation threshold in Mediterranean climates. Desert/steppe and tropical groups continue through their own climate branches. This narrows an obvious geographic-flag overreach; it does not identify jarrah, marri, karri or mallee species, nor does it provide local soil/habitat resolution.


## Southern-hemisphere western-proxy guard (2026-12-17)

The climate selector's `west` flag is defined as longitude west of 30°W, which includes all of South America. It was being used as if it meant western North America, allowing California-specific `oakWest`, `pineWest` and `chaparralWest` proxy sets to be selected in Chile. The generator now derives a narrower `westernNorthAmerica = west and not south` condition for those proxy choices. Southern South America falls through to the generic Mediterranean/steppe selectors rather than borrowing a California-specific set. This remains a coarse structural fallback, not a Chilean species palette.

The Flora world-zone desert gate also now excludes southern-hemisphere deserts from the Sonoran saguaro profile. Those areas retain the conservative generator fallback until a defensible regional desert palette is available; no South American or southern African saguaro assignment is implied.


The same hemisphere distinction now applies to open-steppe shrub density: the higher sagebrush-style western dry-steppe share is restricted to western North America. Southern South American steppe retains the conservative lower-density fallback. This does not claim that the fallback accurately models Patagonian or Chilean steppe communities.


## Southern Mediterranean Flora Pack guard (2026-12-17)

The climate group `mediterranean` previously enabled the Flora Pack's world Mediterranean zone regardless of hemisphere. That zone is explicitly an Old World olive / stone-pine / cypress palette, and is not an appropriate regional species pool for Cape fynbos or Chilean matorral merely because they share a Mediterranean-type climate.

`flora.lua` now withholds that Old World zone for southern-hemisphere Mediterranean climates. Those locations retain the generator's conservative generic climate fallback until evidence-backed Cape and Chile communities are implemented. This does not claim the fallback is botanically accurate; it prevents a known Old World species palette from being presented as a global Mediterranean one.


## Southern-hemisphere temperate Flora Pack guard (2026-12-17)

The same issue also affected the generic `temperate` Flora Pack world zone, whose weighted species list is primarily European / northern-temperate (oak, beech, maple, ash, linden, hornbeam, etc.). A southern-temperate climate label does not establish that species pool for Patagonia, Tasmania, New Zealand or southern African uplands.

`flora.lua` now withholds both `temperate` and `mediterranean` world Flora Pack zones in the Southern Hemisphere. Australia was already excluded by its separate coarse region flag. Until region-specific southern community profiles are available, these locations retain the generator's generic climate structural fallback. This is a conservative anti-misassignment guard, not a complete southern flora solution.
