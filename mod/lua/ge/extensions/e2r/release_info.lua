-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-turf-handoff-12',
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
      uk = 'Страховочный TSStatic-слой использует только ближнее кольцо. Новые патчи добавляются до удаления старых; старые удаляются только после появления минимум восьми живых новых patch-участков. Пустая очередь генератора больше не считается сигналом удалить последнюю страховку.',
      en = 'The TSStatic safety layer uses only the near ring. Incoming patches are staged before old ones are removed; retirement waits for at least eight incoming patch tiles to have live cells. An empty generator queue no longer triggers removal of the last safety carpet.',
    },
    {
      uk = 'MOD INFO прокручивает всё содержимое самого окна; заголовок закреплён сверху, а диагностика показывает скорость, исходные патчи и созданные страховочные участки.',
      en = 'MOD INFO now scrolls the entire app body with a sticky header; diagnostics show vehicle speed, source patches and generated safety tiles.',
    },
  },
  checks = {
    {
      uk = 'После появления в мире проверьте, что трава есть сразу рядом с машиной, а не только после начала движения.',
      en = 'After spawning, verify grass is visible around the vehicle immediately, without needing to drive first.',
    },
    {
      uk = 'Проедьте 1–2 км на скорости 40, 80 и 180+ км/ч. Полного исчезновения травы быть не должно.',
      en = 'Drive 1–2 km at 40, 80 and 180+ km/h. The grass should never disappear completely.',
    },
    {
      uk = 'Во время движения проверьте, что страховочный слой активен, число его участков больше нуля и трава остаётся видимой.',
      en = 'While travelling, verify the safety layer is active, its tile count is non-zero, and grass remains visible.',
    },
    {
      uk = 'В редакторе HUD Apps измените размер и положение EarthNG MOD INFO; прокрутите список до конца.',
      en = 'In the HUD Apps editor, resize and move EarthNG MOD INFO; scroll the app itself from top to bottom.',
    },
  },
  unchanged = {
    uk = 'Страховочный TSStatic-слой ограничен радиусом 48 м вокруг камеры и не увеличивает дальность прорисовки GroundCover.',
    en = 'The TSStatic safety layer is limited to a 48 m radius around the camera and does not increase GroundCover draw distance.',
  },
}
