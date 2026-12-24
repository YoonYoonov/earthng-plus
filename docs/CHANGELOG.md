## Build 0.029 · 2026-12-24
- Replaced the uniform `dirt_crumbly` material on narrow rural field-track overlays with BeamNG's stock `Dirt_road_variation_02` decal, which already depicts paired wheel ruts and dusty shoulders. The original 16:1 texture aspect is restored; road-bed geometry and separate ragged opacity masks are unchanged.
- Regenerated the material pack under `fast_art` v11 and synchronized runtime markers/installer expectation to Build 0.029. In-game visual confirmation is still required.

## Build 0.028 · 2026-12-24
- Removed the standalone custom EarthNG driving radar completely: its window, per-frame map rendering call, heading-up draw-list adapter and radar-only map transform are gone. Implementation: [40ebacee1367](https://github.com/YoonYoonov/earthng-plus/commit/40ebacee1367).
- The standard BeamNG minimap and the full M-map remain unchanged; ordinary map rendering is retained.
- Synchronized runtime version markers and installer expectation to Build 0.028. FPS impact requires in-game confirmation.

## Build 0.027 · 2026-12-23
- Attempted to stop stock BeamNG GroundCover on mapped pedestrian surfaces. The hidden Turf TerrainBlock retains ground height but assigns its no-cover `None` layer on footways, pedestrian paved areas and generated sidewalks. **Not confirmed fixed in-game:** the user tested Build 0.028 and reported that grass still grows through pedestrian sidewalks. Implementation: [a972c9e9eb20](https://github.com/YoonYoonov/earthng-plus/commit/a972c9e9eb20).
- Added a TerrainBlock layer-map regression test for park footways, pedestrian plazas, both generated sidewalks and adjacent grass. Automated verification pending.

## Build 0.026 · 2026-12-23
- Corrected sidewalk exclusion: only actual sidewalk metadata contributes to the pedestrian mask. Kerbs without sidewalks no longer suppress grass on the road verge. Implementation: [49c5d7ebc9f3](https://github.com/YoonYoonov/earthng-plus/commit/49c5d7ebc9f3).
- Added regression coverage for both a real sidewalk and a kerb-only road with `sidewalk=no`. Automated and in-game verification pending.

## Build 0.025 · 2026-12-23
- Replaced the grass-only path check with a shared pedestrian-surface exclusion mask used by all ground vegetation scatter: stock grass, shrubs/ferns, flowers, climate flora, forest-floor herbs, understory and tree placements. Rock scatter remains unaffected. Main implementation: [d808da588b36](https://github.com/YoonYoonov/earthng-plus/commit/d808da588b36); mapped polygon coverage: [8be9362bf263](https://github.com/YoonYoonov/earthng-plus/commit/8be9362bf263).
- The mask now covers mapped footway/path/pedestrian lines and road features, pedestrian/paved area polygons, and sidewalks generated from each road strip's walk/kerb metadata. It keeps a 1.5 m margin for the 2 m lawn grid.
- Tree-row fallback is also suppressed when its placement falls on a pedestrian surface. Regression coverage added for line, polygon and road-sidewalk geometry. Automated tests and in-game verification are pending.

## Build 0.023 · 2026-12-23
- Reverted all tunnel-crossing road experiments to the Build 0.019 generator baseline. The attempted dirt/track-road clipping is removed, including its unverified regression test.
- Kept the Build 0.019 tunnel-aware buried-vehicle recovery and the later empty-manifest fallback fix in world.lua.
- This is a rollback build, not a fix for crossing roads.

## Build 0.022 · 2026-12-23
- Road surfaces emitted before tunnel-volume finalisation are queued and clipped once the road collector's tunnel hook is ready. Surfaces emitted later go directly through the already-configured collector, avoiding nil queue access.
- Preserves the tunnel's own floor while clipping intersecting road/track surfaces. Candidate fix pending generator regression tests and in-game verification.

## Build 0.021 · 2026-12-23
- Road surface triangles are queued until tunnel volumes are finalised and the road collector's bore hook is installed. This ensures crossing dirt/track roads are clipped inside the tunnel clearance while the tunnel's own floor remains.
- Fixed the buried-vehicle recovery guard's empty-collection fallback in world.lua, which previously raised repeated ipairs errors when a tile had no tunnel manifest.
- Automated tests and BeamNG runtime verification are pending.

## Build 0.020
- Tunnel road meshes are now clipped when a different road crosses through the tunnel's clear interior; the tunnel's own floor surface is preserved. Added a regression test for a dirt-track crossing.

## Build 0.019
- Fixed tunnel-aware buried-vehicle recovery: the generator exports compact, serializable convex tunnel volumes in each road manifest, and `LIMIT.unbury()` checks those volumes before moving the vehicle. This avoids relying on a Lua closure that cannot cross the worker bridge. Ordinary buried-vehicle recovery remains enabled outside tunnels.

## Build 0.018
- Fix water cover mode propagation: legacy non-real rendering no longer clips ordinary road/turning-circle water, while tunnel-specific masking remains active.

## Build 0.017 · 2026-12-22
- Corrected the legacy water-cover path: when real-style road rendering is disabled, the generic blocked-cell road mask no longer removes water over ordinary roads or turning circles. Tunnel spans remain separately masked and retain their shallow surface-water sheet.
- Build ID synchronized across runtime metadata, installer and Performance Monitor. Targeted regression tests pending.

## Build 0.016 · 2026-12-22
- Fixed the bore regression test's Lua chunk: it now returns and invokes the inspector function correctly instead of passing a bare function expression to LuaJIT.
- Restored legacy water-over-road behaviour when real-style road rendering is disabled, while retaining tunnel-specific shallow surface water. Narrow-river clipping still checks ordinary roads through the legacy segment mask.
- Synchronized runtime build markers. Targeted test verification is pending.

## Build 0.015 · 2026-12-22
- Fixed the water-cover road mask to share the generator's forward-declared road table; water generation and tunnel-bore tests no longer resolve `ROADS` as a missing global.
- Build ID synchronized across release metadata, installer and Performance Monitor. Full test-suite verification is still pending.

## Historical implementation references

- Narrow rural field-track overlays: the four IDs `ruts_dirt`, `ruts_two`, `ruts_gravel` and `ruts_dry` were unified to use the shared dirt PBR maps, neutral tint and `DIRT` ground material while retaining separate opacity masks. Main change: [788f0b99ea40](https://github.com/YoonYoonov/earthng-plus/commit/788f0b99ea40); follow-up to use the `dirt_crumbly` PBR maps: [81f4012d633b](https://github.com/YoonYoonov/earthng-plus/commit/81f4012d633b).

# Development changelog

Краткая хронология значимых изменений. Подробное текущее состояние — в [STATE.md](STATE.md).

## 2026-12-22
- Git: сохранён прежний development в `experiment/0.1` (commit `3710d8562765355664fd3e6d5bd83294fc4d9531`).
- Git: `development` сброшена на кодовую базу `stable/0.2` (commit `640cbc97c565ec6f903174fdb2ed65f8bd45e3`).
- Начата единая рабочая документация в `development/docs/`.
- Следующий запланированный этап: расширение растительности на основе инвентаризации stock assets BeamNG.drive; новые травы/ground cover, деревья и региональные сообщества, включая Амазонию.
- На момент записи реализация этого этапа ещё не начата.

## Правило
Добавлять сюда только изменения, важные для продолжения разработки: новые функции, существенные исправления, архитектурные решения, неудачные подходы, подтверждённые runtime-результаты и handoff.

- Зафиксировано обязательное правило: каждый комплект runtime-изменений, который пользователь должен установить и запустить, получает новый build ID (+0.001), даже для самой мелкой правки. ID синхронизируется в release_info.lua, install.py, HUD/runtime/JSON и документации до выдачи команд на установку. Документационные правки без установки игры номер не меняют.


## Build 0.003 · 2026-12-22
- Bumped the in-game build/version marker from `0.002` to `0.003` so the updated development package is distinguishable after installation.
- Synchronized `release_info.lua`, Performance Monitor JSON build metadata and `install.py` archive verification.

## Build 0.004 · 2026-12-22\n- Изменён порядок сохранения Performance Monitor: пользовательский каталог, Desktop/EarthNG_Performance_Logs, затем доступные OneDrive/Documents и Documents.\n- Сохранение проверяет фактическое открытие файла и автоматически переходит к следующему каталогу при ошибке.\n- Синхронизированы runtime build marker, installer и документация.\n\n## Build 0.005 · 2026-12-22\n- Перенесено сохранение отчётов в активную пользовательскую папку BeamNG через `FS:getUserPath()`, в подкаталог `EarthNG_Performance_Logs`.\n- Полностью переведены на русский вкладка инструкции, подписи полей и пояснения Performance Monitor.\n- Синхронизированы build markers и установщик.\n\n## Unreleased · EarthNG Performance Monitor
- Added a separate Performance Monitor Lua extension and HUD app.
- Added game-loop timing capture, rolling live stats, percentile/stutter summaries, time-series samples, Lua heap samples and timestamped JSON export.
- Added installer deployment and runtime loading on the EarthNG world.
- Fixed the Lua extension path to BeamNG's nested `e2r/performance/monitor.lua` mapping and registered manual unload mode in `scripts/earth2road_world/modScript.lua` before loading EarthNG.
- Runtime and filesystem behavior still require an in-game validation pass; GPU frame time is not measured.


## Build 0.006 · 2026-12-22
- Убрана попытка создавать каталоги из Performance Monitor: папка должна существовать заранее.
- JSON сохраняется непосредственно в пользовательскую папку Documents: `C:/Users/AlexeyB/Documents/Perfomance Tests BeamNG drive`; путь можно переопределить в поле «Папка для отчётов».
- Синхронизированы runtime build marker, installer и документация.
- Проверка записи файла в BeamNG ожидает подтверждения пользователя.


## Build 0.007 · 2026-12-22
- Удалён прямой файловый ввод-вывод через `io.open` и абсолютный путь Windows.
- Сохранение переведено на штатные API BeamNG: `FS:directoryCreate` и `jsonWriteFile`, по рабочему шаблону существующего `e2r/editstore.lua`.
- JSON сохраняется в `settings/earthng/performance/` внутри активной пользовательской папки BeamNG; после записи проверяются существование и размер файла через FS.
- Синхронизированы build markers и установщик. Требуется подтверждение runtime-записи в игре.


## Build 0.008 · 2026-12-22
- Отключён frame sampling и расчёт live-статистики, пока запись не запущена; `onUpdate` сразу выходит в idle-состоянии.
- Добавлено сворачивание Performance Monitor до компактной строки заголовка с кнопкой разворачивания.
- Синхронизированы Lua build marker, release info и EXPECTED_BUILD_ID установщика.


## Build 0.014 · 2026-12-22
- Tunnel roads are registered in the water-cover mask. Deep WaterBlock volumes stop at tunnel corridors, while thin 0.08 m surface-only blocks preserve an uninterrupted lake/sea surface above them.
- The tunnel cutter reaches 1.5 m below the road floor to remove shallow foundation intrusions.
- city3d static DAE replacements, facade accessories and loose displays are suppressed when a tunnel intersects the building footprint or lies within the 3 m foundation probe; the normal building geometry remains and is clipped by the tunnel cutter.
- Added regression coverage for tunnel-safe city3d fallback and shallow water above submerged tunnels. BeamNG runtime validation is still required.

## Build 0.013 · 2026-12-22
- Fixed tunnel clipping at partial polygon intersections: outside wall and foundation fragments are preserved when the remaining inside polygon collapses during plane clipping.

## Build 0.012 · 2026-12-22
- Tunnel portal shells are clipped against intersecting tunnel volumes, removing internal concrete walls at junctions while keeping each tunnel's own shell.
- Tunnel carving now also clips building facade and `col_bldg` collision geometry inside the tunnel clearance, so foundations no longer block the carriageway.
- Added two focused regression tests for intersecting tunnels and building-wall/collision clearance.

## Build 0.011 · 2026-12-22
- Исправлено объединение сеток соседних тайлов: пустой слой тоннеля теперь имеет приоритет над обычной землёй в общей точке, поэтому соседний тайл не может закрыть вход.
- Добавлен регрессионный тест на конфликт пустой ячейки с обычной ячейкой соседнего тайла.

## Build 0.010 · 2026-12-22
- Исправлено вырезание тоннелей в TerrainBlock: сетка проверяет трубу и на высоте DEM, и на фактической высоте поверхности земли.
- Квадраты TerrainBlock дополнительно помечаются отверстиями, если в тоннель попадает любой из их углов, включая границы соседних тайлов.
- Пустые ячейки сохраняют высоту поверхности, но получают пустой слой TerrainBlock, чтобы не создавать земляную стенку поперёк входа.
- Добавлены проверки обработки пустых ячеек и стыка тайлов. Runtime-проверка тоннелей в BeamNG ожидает подтверждения пользователя.

## Build 0.009 · 2026-12-22
- Исправлен fallback офлайн-карты: при ошибке загрузки PNG-тайла используется более грубый родительский тайл; ошибочный ресурс запоминается, чтобы не повторять неудачную загрузку каждый кадр.
- Установщик проверяет все уникальные тайлы basemap по PNG signature, SHA-1-префиксу имени и фактическому декодированию Pillow; проблемы выводятся как предупреждения с путями.
- Синхронизированы Performance Monitor BUILD, `release_info.lua` и `EXPECTED_BUILD_ID` установщика.
- Проверка восстановления карты в BeamNG ожидает подтверждения пользователя.
