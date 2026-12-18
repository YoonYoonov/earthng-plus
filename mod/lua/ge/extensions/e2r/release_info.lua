-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-groundcover-diagnostics-21',
  status = {
    uk = 'Диагностическая сборка: телеметрия GroundCover автоматически записывается в settings/earthng_groundcover_diagnostics.jsonl каждые 0,75 с. Алгоритм травы не менялся.',
    en = 'Diagnostic build: GroundCover telemetry is automatically written to settings/earthng_groundcover_diagnostics.jsonl every 0.75 s. Grass behavior is unchanged.',
  },
  changes = {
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
