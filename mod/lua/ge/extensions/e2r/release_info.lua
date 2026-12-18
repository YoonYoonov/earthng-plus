-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-turf-guard-10',
  status = {
    uk = 'Возвращён штатный способ пересоздания TerrainBlock. Во время первоначального заполнения и переноса рядом с камерой работает временный TSStatic-слой, пока GroundCover не восстановится.',
    en = 'Restored the established TerrainBlock reload path. A nearby temporary TSStatic layer bridges initial GroundCover population and later terrain moves.',
  },
  changes = {
    {
      uk = 'Убрано непроверенное перемещение скрытого TerrainBlock через setPosition с ручной перезаписью всех чанков.',
      en = 'Removed the unverified hidden TerrainBlock setPosition move with manual full-chunk rewriting.',
    },
    {
      uk = 'Страховочный TSStatic-слой работает, пока не появится базовый слой короткой травы GroundCover, а также во время переноса блока и ещё четыре секунды после него.',
      en = 'The TSStatic safety layer now stays active until base short-grass GroundCover exists, and during terrain moves plus four seconds afterward.',
    },
    {
      uk = 'В MOD INFO появилась отдельная прокручиваемая область для всего текста и списка тестов.',
      en = 'MOD INFO now has a dedicated scrollable content area for the full text and test checklist.',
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
      uk = 'Проверьте, что страховочный слой исчезает только после появления базового GroundCover.',
      en = 'Verify the safety layer retires only after base GroundCover is present.',
    },
    {
      uk = 'В редакторе HUD Apps измените размер и положение EarthNG MOD INFO; прокрутите список до конца.',
      en = 'In the HUD Apps editor, resize and move EarthNG MOD INFO; scroll its content to the bottom.',
    },
  },
  unchanged = {
    uk = 'Страховочный TSStatic-слой ограничен ближней зоной вокруг камеры и не увеличивает дальность прорисовки GroundCover.',
    en = 'The TSStatic safety layer is limited to the nearby camera area and does not increase GroundCover draw distance.',
  },
}
