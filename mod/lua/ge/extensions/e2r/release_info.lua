-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-groundcover-local-refresh-22',
  status = {
    uk = 'Исправлено восстановление GroundCover после перемещения TerrainBlock: ячейки вокруг машины обновляются через updateGrid. Телеметрия продолжает записываться в settings/earthng_groundcover_diagnostics.jsonl.',
    en = 'GroundCover recovery after TerrainBlock moves now refreshes camera-local cells through updateGrid. Telemetry continues to be written to settings/earthng_groundcover_diagnostics.jsonl.',
  },
  changes = {
    {
      uk = 'После postApply локально перестраиваются ячейки GroundCover в радиусе still.leaveM вокруг машины, даже если diff не нашёл изменившихся чанков; глобальный flush оставлен резервным путём при отсутствии позиции машины.',
      en = 'After postApply, GroundCover cells within still.leaveM of the car are rebuilt locally even when the terrain diff contains no changed chunks; a global flush remains the fallback when the car position is unavailable.',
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
      uk = 'Оставьте MOD INFO открытым и проедьте один и тот же участок на 30, затем 50, затем 70+ км/ч. На каждой скорости подождите 10–15 секунд.',
      en = 'Keep MOD INFO open and drive the same stretch at 30, then 50, then 70+ km/h. Hold each speed for 10–15 seconds.',
    },
    {
      uk = 'Сделайте скриншот раздела «Диагностика работы GroundCover» на скорости 70+ км/ч, пока штатные счётчики отрисовки показывают ноль.',
      en = 'Capture the GroundCover runtime diagnostics section at 70+ km/h while native render counters show zero.',
    },
    {
      uk = 'После остановки подождите 5 секунд и сделайте второй скриншот. Не перезапускайте уровень до получения обоих снимков.',
      en = 'After stopping, wait 5 seconds and capture a second screenshot. Do not restart the level before both captures.',
    },
  },
  unchanged = {
    uk = 'Штатная система TSStatic-кустов не изменялась.',
    en = 'The existing TSStatic tuft system was not changed.',
  },
}
