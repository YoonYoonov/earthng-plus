# Development changelog

Краткая хронология значимых изменений. Подробное текущее состояние — в [STATE.md](STATE.md).

## 2026-12-22
## Build 0.013 · 2026-12-22
- Исправлен постоянный quarantine общей очереди коллизий стволов: после трёх подряд ошибок createNewItem очередь больше не очищается и не блокируется навсегда.
- Ошибочная запись возвращается в хвост общей trunk-очереди с коротким backoff; остальные деревья продолжают проходить очередь, а успешная вставка сбрасывает backoff. Устаревшая запись автоматически пропускается после выгрузки её тайла.
- Установщик проверяет наличие механизма повторных попыток; build markers синхронизированы на 0.013.
- Runtime-проверка длительной поездкой после стриминга новых тайлов ещё требуется.

## Build 0.012 · 2026-12-22
- Исправлен фильтр статичных коллизий стволов: полноразмерные деревья больше не исключаются из-за render scale ниже 0.75. Уличные деревья штатно размещаются с scale 0.65, и это значение не связано с толщиной ствола.
- Удалено широкое исключение `filler`: варианты вроде `scots_pine_filler` являются моделями сосны, а не автоматически кустами. Отсев кустов/травы/папоротников и низких растений по имени и высоте сохранён.
- Добавлены регрессионные тесты для scale 0.65, кипариса и варианта сосны; установщик проверяет маркер новой политики.
- Runtime-подтверждение в BeamNG ещё требуется.

## Build 0.011 · 2026-12-22
- Исправлена изоляция ошибок Forest: три последовательные ошибки создания одного типа больше не отключают всю систему Forest на оставшуюся сессию.
- Счётчик ошибок ведётся отдельно для каждого ключа очереди; успешное создание сбрасывает его. После трёх подряд ошибок блокируется только проблемный тип, его ожидающие добавления очищаются, причина и ключ записываются в лог.
- Добавлена проверка нового защитного маркера в установщике. Build markers синхронизированы.
- Это устраняет системный путь, способный оставить последующие тайлы без Forest-объектов, но точная причина симптома Build 0.010 пока не подтверждена; runtime-проверка ожидает.

## Build 0.010 · 2026-12-22
- Добавлен collision-only DAE mod/earthng/planet/collision/tree_trunk.dae: капсула ColCapsule-1, диаметр 0.32 м, высота 3 м; видимых LOD нет.
- world.lua ставит отдельные статичные proxy Forest items для подходящих деревьев; кусты, папоротники, декоративные растения, тонкие/очень маленькие варианты исключаются по имени и высоте.
- knock.lua: деревья и кусты больше не переводятся в knockdown; разрушаемыми остаются только явно перечисленные уличные объекты.
- Синхронизированы release_info.lua, Performance Monitor BUILD, install.py и документация. Установщик дополнительно проверяет XML коллайдера, иерархию collision-1/ColCapsule-1 и build marker Performance Monitor.
- Важно: DAE импорт, отсутствие видимой геометрии, фактические столкновения и влияние на производительность ещё требуют проверки в BeamNG.

## Git promotion · 2026-12-22
- PR #1: development → stable/0.2, 91 commits, 16 files; merge commit 568a496cdd46e20886939ae0ba0487a69f17c17a.
- stable/0.2 закреплена на проверенном Build 0.009; дальнейшая работа с деревьями ведётся только в development.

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


## Build 0.009 · 2026-12-22
- Исправлен fallback офлайн-карты: при ошибке загрузки PNG-тайла используется более грубый родительский тайл; ошибочный ресурс запоминается, чтобы не повторять неудачную загрузку каждый кадр.
- Установщик проверяет все уникальные тайлы basemap по PNG signature, SHA-1-префиксу имени и фактическому декодированию Pillow; проблемы выводятся как предупреждения с путями.
- Синхронизированы Performance Monitor BUILD, `release_info.lua` и `EXPECTED_BUILD_ID` установщика.
- Проверка восстановления карты в BeamNG ожидает подтверждения пользователя.
