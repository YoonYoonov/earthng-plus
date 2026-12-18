-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-turf-motion-11',
  status = {
    uk = 'Возвращён штатный способ пересоздания TerrainBlock. Половинный TSStatic-страховочный слой ближней травы теперь работает всё время движения, а не выключается только потому, что объект GroundCover уже существует. На спавне он страхует первые 30 секунд.',
    en = 'Restored the established TerrainBlock reload path. A half-density near TSStatic safety ring stays active while travelling, rather than shutting off just because a GroundCover object exists. It also covers the first 30 seconds after spawn.',
  },
  changes = {
    {
      uk = 'Убрано непроверенное перемещение скрытого TerrainBlock через setPosition с ручной перезаписью всех чанков.',
      en = 'Removed the unverified hidden TerrainBlock setPosition move with manual full-chunk rewriting.',
    },
    {
      uk = 'Страховочный TSStatic-слой использует только ближнее кольцо (примерно половина купин) и работает во время движения, 2,5 секунды после остановки, первые 30 секунд после спавна и во время переноса TerrainBlock.',
      en = 'The TSStatic safety layer uses only the near ring (about half the tufts) and stays active while travelling, 2.5 seconds after stopping, for the first 30 seconds after spawn, and during TerrainBlock moves.',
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
