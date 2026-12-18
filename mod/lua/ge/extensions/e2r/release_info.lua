-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-groundcover-collision-safe-26',
  status = {
    uk = 'После перемещения TerrainBlock выполняется штатный flush GroundCover в том же кадре. Скрытый TerrainBlock исключается из физики через disableCollision без перемещения вниз/вверх; добавлена диагностика совместимости.',
    en = 'After a TerrainBlock move, the engine GroundCover flush runs after the final transform. The hidden TerrainBlock now uses SceneObject:disableCollision instead of transform changes during collision rebuilds, where supported; compatibility fallback is instrumented.',
  },
  changes = {
    {
      uk = 'После postApply и последнего setPosition вызывается штатное восстановление GroundCover в том же кадре; локальная очередь с тысячами повторных участков удалена.',
      en = 'The engine GroundCover regeneration flush is called after TerrainBlock moves; the ineffective local refresh queue and its repeated chunk merging were removed.',
    },
    {
      uk = 'Добавлена автоматическая запись телеметрии в JSONL-файл в папке settings игры; HUD остаётся дополнительным средством просмотра.',
      en = 'Added automatic telemetry recording to a JSONL file in the game settings folder; the HUD remains an optional viewer.',
    },
    {
      uk = 'Полностью удалён временный TSStatic handoff, который зависел от патчей генератора и не управлял штатными ячейками GroundCover.',
      en = 'Removed the temporary TSStatic handoff, which depended on generator patches and did not control native GroundCover cells.',
    },
    {
      uk = 'Добавлены реальные счётчики GroundCover: отрисованные ячейки, билборды, пакеты и инстансные формы.',
      en = 'Added native GroundCover counters: rendered cells, billboards, batches, and instanced shapes.',
    },
    {
      uk = 'Параметр lockFrustum принудительно выключен; скрытый TerrainBlock больше не перемещается при перестройке коллизии, если доступен disableCollision.',
      en = 'lockFrustum is explicitly disabled after copying stock definition fields so a debug setting cannot freeze the camera frustum used for grass generation.',
    },
    {
      uk = 'Прокрутка и перетаскивание EarthNG MOD INFO не менялись.',
      en = 'EarthNG MOD INFO scrolling and dragging were left unchanged.',
    },
  },
  checks = {
    {
      uk = 'Проверьте езду на 30–70 км/ч и несколько перестроек коллизии. В журнале terrainCollisionDisabled должен быть true, collisionSinkFallbacks — 0.',
      en = 'Keep MOD INFO open and drive the same stretch at 30, then 50, then 70+ km/h. Hold each speed for 10–15 seconds.',
    },
    {
      uk = 'Сравните camera, stepX/stepY, blockX/blockY и terrainObjectX/terrainObjectY; проверьте, что GroundCover-объекты существуют и их radius/gridSize/lockFrustum не меняются.',
      en = 'Check that terrainCollisionDisabled is true, collisionSinkFallbacks stays 0, and renderedCells/renderedBillboards no longer collapse during ordinary collision rebuilds.',
    },
    {
      uk = 'Счётчики renderedCells/renderedBillboards записываются каждые 0.25 с, чтобы сопоставить их с перемещением камеры и состоянием объектов.',
      en = 'The renderedCells and renderedBillboards counters should recover while driving, not only after stopping.',
    },
  },
  unchanged = {
    uk = 'Штатная система TSStatic-кустов не изменялась.',
    en = 'The existing TSStatic tuft system was not changed.',
  },
}
