-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-groundcover-refresh-queue-23',
  status = {
    uk = 'Исправлено сохранение локальной очереди GroundCover: последующие terrain-патчи больше не должны затирать обновление ячеек после postApply. Телеметрия записывается в settings/earthng_groundcover_diagnostics.jsonl.',
    en = 'Preserved the local GroundCover refresh queue when later terrain patches arrive after postApply. Telemetry is written to settings/earthng_groundcover_diagnostics.jsonl.',
  },
  changes = {
    {
      uk = 'Очередь локального обновления GroundCover после postApply теперь объединяется с последующими terrain-патчами, а не теряется при завершении очередного gather.',
      en = 'The local GroundCover refresh queue created after postApply is now merged into subsequent terrain patches instead of being discarded when a gather finishes.',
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
      uk = 'Параметр lockFrustum принудительно выключен после чтения параметров штатных определений, чтобы случайная отладочная настройка не замораживала положение камеры для генерации травы.',
      en = 'lockFrustum is explicitly disabled after copying stock definition fields so a debug setting cannot freeze the camera frustum used for grass generation.',
    },
    {
      uk = 'Прокрутка и перетаскивание EarthNG MOD INFO не менялись.',
      en = 'EarthNG MOD INFO scrolling and dragging were left unchanged.',
    },
  },
  checks = {
    {
      uk = 'Оставьте MOD INFO открытым, проедьте участок с несколькими перемещениями TerrainBlock и остановитесь после появления проблемы. После выхода из игры отправьте settings/earthng_groundcover_diagnostics.jsonl.',
      en = 'Keep MOD INFO open and drive the same stretch at 30, then 50, then 70+ km/h. Hold each speed for 10–15 seconds.',
    },
    {
      uk = 'Проверьте в логе, что patchMoveRefresh остаётся true во время обработки объединённой очереди, а patchRemaining постепенно уменьшается.',
      en = 'Check the log to confirm patchMoveRefresh stays true while the merged queue is processed and patchRemaining gradually decreases.',
    },
    {
      uk = 'Счётчики renderedCells и renderedBillboards должны восстанавливаться не только после остановки, но и во время движения.',
      en = 'The renderedCells and renderedBillboards counters should recover while driving, not only after stopping.',
    },
  },
  unchanged = {
    uk = 'Штатная система TSStatic-кустов не изменялась.',
    en = 'The existing TSStatic tuft system was not changed.',
  },
}
