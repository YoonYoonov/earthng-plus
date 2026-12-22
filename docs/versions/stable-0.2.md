# Stable 0.2 — рабочая память версии

Статус: текущая стабильная версия Build 0.009; development продолжается отдельно.  
Исходный base commit: `640cbc97c565ec6f903174fdb2ed65f8bd45e3`.  
Promotion из development: PR #1, merge commit `568a496cdd46e20886939ae0ba0487a69f17c17a` (91 commits, 16 changed files).

## Что заметно изменилось относительно stable/0.1
Сравнение веток показало 248 коммитов впереди у stable/0.2 (0 позади на момент сравнения). Среди изменений, видимых в diff:
- переработка `turf.lua` и `world.lua`, развитие GroundCover/ground-cover streaming и климатических наборов;
- улучшения `detail.lua`, `generator.lua` и fast-art/style;
- release/build info и отдельные in-game debug apps (Grass Debug, Surface Probe, Build Number);
- диагностика GroundCover и тесты surface probe/tileworker;
- дополнительные рабочие заметки по turf stability и development;
- изменения installer/build tooling.

Это верхнеуровневая выжимка diff, а не полный список всех 248 коммитов. Для конкретного изменения смотреть git history.

## Ground cover / трава
- `turf.lua`: скрытый TerrainBlock служит источником для native GroundCover; высоты и layer map строятся по данным генератора.
- Основные параметры/механизмы в коде: `M.N`, `M.SQUARE`, `M.EDGE`, `M.NEAR`, `M.PATCH`, `M.PATCH_CHUNK`, `M.PATCH_CALLS`, `M.PATCH_MS`, `M.MOVE`, `M.GROW_CHUNKS`, `M.STILL`.
- Используются разные слои для grass/lush/dry/crop/forest/pine/verge и bare surfaces.
- Для климатов выбираются stock GroundCover definitions из файлов BeamNG.
- Ветка содержит историю расследований и экспериментов в `docs/DEVELOPMENT_LOG_0.2.md` и `docs/vegetation/TURF_STABILITY_AND_BIOME_PLAN.md`. Эти документы содержат исторические статусы и не должны автоматически восприниматься как текущее состояние: сверять с кодом и последними пользовательскими наблюдениями.
- По пользовательскому наблюдению, после чистой переустановки Windows проблема с поздним LOD деревьев исчезла. Причина не установлена; не приписывать исправление конкретному изменению мода.

## Текущий статус версии
- Stable/0.2 получила проверенный development snapshot Build 0.009; prototype tree-trunk collision Build 0.010 в stable не входит.
- Новое расширение ассортимента растительности (неиспользуемые stock species, трава, деревья, дополнительные регионы/биомы, включая Амазонию) — следующий планируемый этап, ещё не реализован в рамках этой задачи.
- Перед реализацией провести инвентаризацию текущего использования assets и не добавлять дубликаты.
