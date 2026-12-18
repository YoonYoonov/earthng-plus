-- The text shown by the in-game MOD INFO panel. Update this file for each test build.
-- Keep the build id unique so the player can identify the exact package they installed.
return {
  version = '0.2',
  build = '0.2-turf-stability-02',
  status = {
    uk = 'Сборка с переносом TerrainBlock без полной перезагрузки сетки травы.',
    en = 'Build that moves TerrainBlock without reloading the full grass grid.',
  },
  changes = {
    {
      uk = 'Ошибки отдельных GroundCover больше не должны сносить все остальные покрытия.',
      en = 'A failed GroundCover should no longer remove all the other working covers.',
    },
    {
      uk = 'При временном отсутствии данных о регионе сохраняется последний известный климат.',
      en = 'Temporary missing region data keeps the last confirmed climate set.',
    },
    {
      uk = 'При обычном переносе TerrainBlock обновляются только изменившиеся ближайшие чанки без полной перезагрузки .ter.',
      en = 'Normal TerrainBlock moves patch changed nearby chunks in place instead of reloading the full .ter.',
    },
    {
      uk = 'Смена качества использует поэтапную замену покрытий, а не мгновенное удаление старых.',
      en = 'Quality changes use staged cover replacement instead of immediately deleting the old covers.',
    },
  },
  checks = {
    {
      uk = 'Постоять на месте 2–3 минуты: трава рядом с машиной не должна пропадать.',
      en = 'Stand still for 2–3 minutes: nearby grass should not disappear.',
    },
    {
      uk = 'Медленно ехать и несколько раз остановиться: ближняя трава должна оставаться и восстанавливаться.',
      en = 'Drive slowly and stop several times: nearby grass should remain and recover.',
    },
    {
      uk = 'Повторить участок, где трава исчезала: разогнаться до 80 км/ч и проехать 1–2 км; проверить, остаётся ли трава при переносе блока.',
      en = 'Repeat the trigger: reach 80 km/h and drive 1–2 km; check that grass stays visible during TerrainBlock movement.',
    },
    {
      uk = 'После основного теста проверить 180–250 км/ч и смену плотности травы.',
      en = 'After the main test, check 180–250 km/h and changing grass density.',
    },
  },
  unchanged = {
    uk = 'Региональные модели, наборы травы и палитра в этой сборке не менялись.',
    en = 'Regional grass models, climate sets and the palette are unchanged in this build.',
  },
}
