# EarthNG Plus — рабочее состояние

Build 0.027: GroundCover exclusion is now applied as a hard no-cover TerrainBlock layer on pedestrian surfaces. The height remains intact; the `None` layer prevents the engine's stock grass from being generated over footways, paved pedestrian areas and generated sidewalks. A dedicated TerrainBlock layer-map regression test covers those surfaces and adjacent grass. Automated tests and in-game verification pending.
Текущая задача: проверить Build 0.027 на штатном BeamNG Ground Cover вдоль пешеходных дорожек, площадей и тротуаров. Текущий development build ID: `0.027` (маркеры синхронизированы в `release_info.lua`, `install.py` и Performance Monitor). Не устанавливать до прохождения тестов; runtime-проверка потребуется отдельно.
Build 0.024–0.026 did not solve the user's stock GroundCover issue. Their vegetation-spawner and sidewalk-mask changes are superseded for this task. Build 0.027 fixes the missing hard exclusion in `VEG.groundGridSample`: `groundLawn()` could return no lawn, but the later bare-ground fallback could still assign a grass layer. The new test checks the hidden TerrainBlock's encoded layer for mapped footways, paved pedestrian areas, both generated sidewalks, and nearby grass.

Build 0.024 was tested by the user and failed to remove all vegetation from parks and sidewalks; it is superseded by 0.026. Build 0.025 exposed an overbroad kerb mask and is also superseded. The new build uses one pedestrian-surface mask for every vegetation placement path. Automated tests and in-game verification are pending.
- Реализован первый runtime/UI слой: отдельное Lua extension и HUD app.
- Сэмплируется GE onUpdate dtReal; метрика обозначена как game-loop frame time, не GPU frame time.
- Записываются average FPS, 1% low, P50/P95/P99, max frame time, stutters >33.3/50/100 ms, 0.25 s time series и Lua heap samples.
- Результат сохраняется отдельным timestamped JSON; имя файла не перезаписывается.
- Режимы warm/cold, маршрут, повтор и окружение вводятся в HUD вручную.
- UI app устанавливается через install.py; runtime extension загружается из e2r/world.lua.
- Исправлен путь Lua extension: BeamNG разрешает `e2r_performance_monitor` как `lua/ge/extensions/e2r/performance/monitor.lua`; manual unload mode зарегистрирован в `scripts/earth2road_world/modScript.lua` до загрузки EarthNG. Исправление внесено в development, ожидает повторной проверки в игре.
- Пока не проверено в самой игре: фактический frame delta, корректность сохранения JSON через штатные API BeamNG и overhead.
- Не заявлять GPU time, CPU/GPU utilization, system RAM или автоматическое считывание версии/машины/графики. Эти поля пока ручные или отсутствуют.

Build 0.004: добавлен перебор пользовательского и резервных каталогов сохранения JSON. Runtime-проверка показала, что создание каталога всё ещё не работает.

Build 0.005: сохранение через `FS:getUserPath()` в `EarthNG_Performance_Logs` не сработало на компьютере пользователя.

Build 0.006: попытка писать через `io.open` в абсолютный путь Documents завершилась ошибкой открытия файла.

Build 0.007: запись переведена на штатные API BeamNG `FS:directoryCreate` + `jsonWriteFile`, по тому же шаблону, который уже используется в `e2r/editstore.lua` для сохранения пользовательских данных. Путь относительно user folder: `settings/earthng/performance/`. После записи проверяются `FS:fileExists` и `FS:fileSize`. Runtime-проверка в игре всё ещё необходима.

Build 0.008: `onUpdate` немедленно выходит, если запись не активна; frame sampling, накопление статистики, сортировки и публикация выполняются только во время записи. В HUD добавлена кнопка сворачивания до компактной строки заголовка.

Build 0.009: если PNG-тайл офлайн-карты не загружается, `planetMap.lua` помечает его повреждённым и загружает более грубый родительский тайл вместо пустого участка; повреждённый файл не пробуется каждый кадр. Установщик проверяет сигнатуру PNG, SHA-1-префикс имени и декодирование каждого уникального тайла, выводя предупреждение и список проблем. Runtime-проверка восстановления карты в BeamNG ещё не выполнена.

Build 0.015: глубокая вода исключается из тоннельного коридора, но над ним остаётся тонкий слой поверхности. Статические city3d-здания над тоннелем заменяются стандартной геометрией с поддержкой вырезания; нижняя граница вырезания расширена на 1.5 м. Требуется проверка в BeamNG.

Следующий шаг: проверить исправления Build 0.016 тестами `test_generator.py` и `test_shore.py`, затем остальными целевыми модулями. До прохождения проверок не устанавливать сборку. После статической проверки выполнить runtime-тест подводных тоннелей, фундаментов, пересечений и входов/выходов.

## Ветки и база
- `development` — основная рабочая ветка; документация ведётся только здесь.
- `stable/0.2` — кодовая база, от которой начата текущая development-линия.
- `stable/0.1` — предыдущий зафиксированный snapshot.
- `experiment/0.1` — сохранённый прежний development, HEAD `3710d8562765355664fd3e6d5bd83294fc4d9531`.
- На момент подготовки заметки `development` и `stable/0.2` указывали на один commit; после добавления этих docs development закономерно получит отдельные commits.

Не делать force-reset stable-веток. Не писать в `master` без прямого разрешения.

## Текущая техническая база
- Основная игровая реализация: `mod/lua/ge/extensions/e2r/`.
- Генерация растительности и выбор моделей: в первую очередь `generator.lua`, `flora.lua`, `biome.lua`, `turf.lua`; проверять реальные вызовы и потоки перед изменением.
- `turf.lua` реализует engine GroundCover на скрытом TerrainBlock, с локальными patch/updateGrid механизмами и климатическими наборами.
- `flora.lua` отвечает за видовую/региональную растительность и интеграцию optional flora pack.
- `generator.lua` также создаёт растительность основного генератора. Не считать, что все деревья/кусты проходят через `flora.lua`.
- В репозитории есть инвентаризация BeamNG assets: `BeamNG_Vegetation_Asset_DB/` и скрипты сканирования/валидации. Проверить актуальность датасета перед выводами.
- Существующие исследования растительности находятся в `docs/vegetation/`; использовать как исходные материалы, но проверять их выводы по текущему коду и данным.

## Важные наблюдения / ограничения
- Нельзя утверждать, что модель отсутствует в моде, только потому что её нет в одном наборе: проверить все генераторы, climate sets, fallback и optional packs.
- Для каждого кандидата различать: asset есть в установке BeamNG; asset валиден/имеет зависимости; asset доступен через VFS; asset уже используется где-либо в EarthNG; asset реально выбирается в runtime.
- Новые виды должны подбираться по месту обитания/климату/биому, а не добавляться одним глобальным списком.
- Для Амазонии отдельно учитывать слои леса: canopy/emergent, understory, palms, tree ferns, bamboo/lianas, shrubs, ground plants, wetlands/riparian vegetation. Не считать этот список утверждённым составом до сверки с доступными моделями.
- Не менять одновременно селекторы видов, географический resolver и runtime spawning без необходимости.
- Пользователь не хочет лишних тестов/диагностик. Не запускать тяжёлые тесты и не предлагать повторять уже закрытые проверки без конкретной причины.
- Проблема позднего LOD деревьев исчезла после чистой переустановки Windows; точная причина не установлена. Не возвращаться к этой диагностике без нового проявления.

## Следующий план
1. Прочитать текущие `generator.lua`, `flora.lua`, `biome.lua`, `turf.lua` и связанные таблицы наборов.
2. Сопоставить текущие модели/виды с инвентаризацией BeamNG assets. Получить список доступных, но не используемых моделей.
3. Разделить кандидатов на деревья, кустарники, травы/цветы, папоротники, водные/болотные растения и прочие ground-cover виды.
4. Для каждого кандидата записать asset path, зависимости/materials, LOD/формат, климат/биом и предполагаемый слой.
5. Составить компактную матрицу регионов/сообществ, начиная с Амазонии и других крупных недостающих биомов.
6. Реализовать небольшими этапами: сначала корректная доступность/выбор ограниченного набора, затем расширение сообществ и регионов.
7. После каждого этапа обновить этот файл и CHANGELOG. Фактический runtime-статус помечать отдельно.

## Правила ведения этой памяти
- **Обязательное правило build-версии:** любое изменение кода/ресурсов/конфигурации в `development`, которое пользователь должен получить через `git pull`, установить и запустить в BeamNG, требует увеличения build ID на `0.001`, даже если изменение крошечное или состоит из одной строки. Следующая версия после `0.017` — `0.018`. Один комплект изменений, выдаваемый пользователю для одной установки, получает один новый номер; не увеличивать номер отдельно за каждый файл внутри этого комплекта.
- При каждом таком обновлении синхронно менять `mod/lua/ge/extensions/e2r/release_info.lua` (version и build), `install.py` (`EXPECTED_BUILD_ID`), а также все runtime/UI/JSON места, которые показывают или записывают build ID. Проверить поиском по репозиторию, что старый ID не остался в активных маркерах. Добавить запись в `CHANGELOG.md` и указать новый ID здесь.
- Не просить пользователя устанавливать runtime-изменения, пока маркер не увеличен и установщик не проверяет новый ID. Документационные правки, которые не требуют установки/запуска игры, сами по себе номер не увеличивают.
- Это handoff для следующего чата, не пользовательская документация.
- Обновлять после существенного изменения кода/архитектуры/решения, не после каждой мелочи.
- Всегда указывать точные пути, функции, commit/build IDs, что проверено и что осталось.
- Разделять факты, гипотезы и планы. Не объявлять задачу завершённой без подтверждения.
- Перед окончанием чата обновить Current task, Completed, Known issues и Next steps.
