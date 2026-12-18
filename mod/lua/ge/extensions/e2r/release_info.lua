-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-turf-handoff-17',
  status = {
    uk = 'Возвращён штатный способ пересоздания TerrainBlock. TSStatic-страховка теперь сначала создаёт и фактически отображает новые участки травы, и только затем удаляет старые. Если генератор временно не отдаёт новые патчи, последняя видимая страховочная трава сохраняется.',
    en = 'Restored the established TerrainBlock reload path. The TSStatic safety layer now stages incoming grass patches and waits until replacement cells are actually live before retiring the previous visible patches. If the generator briefly supplies no new patches, the last visible safety grass is retained.',
  },
  changes = {
    {
      uk = 'Убрано непроверенное перемещение скрытого TerrainBlock через setPosition с ручной перезаписью всех чанков.',
      en = 'Removed the unverified hidden TerrainBlock setPosition move with manual full-chunk rewriting.',
    },
    {
      uk = 'Страховочный TSStatic-слой получил отдельный поток и предварительно загружает исходные патчи в радиусе 256 м. Старые живые ячейки не удаляются, пока в текущей зоне не готовы минимум восемь новых ячеек; для передачи предусмотрен отдельный запас памяти.',
      en = 'The TSStatic safety layer now has a dedicated creation stream and its own near-object reserve. The ordinary detail stream can no longer evict its cells through the shared global cap. The safety stream advances every frame; old patches are retired only after at least eight replacement patches have live cells.',
    },
    {
      uk = 'MOD INFO получил отдельную внутреннюю область прокрутки с явными границами; прокрутка больше не зависит от overflow корневого элемента приложения. Заголовок остаётся закреплённым внутри прокручиваемой области.',
      en = 'MOD INFO now uses the same inline-template architecture as the working EarthNG app. It has its own draggable vertical scrollbar, wheel scrolling, PageUp/PageDown keyboard support, and track paging.',
    },
  },
  checks = {
    {
      uk = 'После появления в мире проверьте, что трава есть сразу рядом с машиной, а не только после начала движения.',
      en = 'After spawning, verify grass is visible around the vehicle immediately, without needing to drive first.',
    },
    {
      uk = 'Проедьте не менее 3 км, включая несколько переносов TerrainBlock, на скорости 40, 80, 180 и 250 км/ч. Полного исчезновения травы быть не должно.',
      en = 'Drive 1–2 km at 40, 80 and 180+ km/h. The grass should never disappear completely.',
    },
    {
      uk = 'Во время движения проверьте, что резерв заранее содержит патчи, рядом есть готовые ячейки, а старые ячейки не удаляются до готовности новых.',
      en = 'While travelling, verify the safety layer is active, its tile count is non-zero, and grass remains visible.',
    },
    {
      uk = 'В редакторе HUD Apps измените размер и положение EarthNG MOD INFO; прокрутите список до конца.',
      en = 'In the HUD Apps editor, resize and move EarthNG MOD INFO; scroll the app itself from top to bottom.',
    },
  },
  unchanged = {
    uk = 'Страховочный TSStatic-слой предварительно собирает исходные патчи в радиусе 256 м, но создаёт видимые объекты только в пределах прежнего grassM и ближнего кольца. Дальность прорисовки не увеличивается.',
    en = 'The TSStatic safety layer is limited to a 48 m radius around the camera. Its reserve uses the existing grassM and does not increase draw distance.',
  },
}
