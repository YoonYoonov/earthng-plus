-- The text shown by the in-game MOD INFO panel. Update this file for each test build.
-- Keep the build id unique so the player can identify the exact package they installed.
return {
  version = '0.2',
  build = '0.2-turf-stability-01',
  status = {
    uk = 'Сборка для проверки стабильности травяного покрытия и переноса TerrainBlock.',
    en = 'Build focused on grass-cover stability and TerrainBlock movement.',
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
      uk = 'После перемещения травяные слои восстанавливаются локально, без обязательного полного сброса.',
      en = 'After TerrainBlock movement, still-only grass is refreshed locally instead of always flushing everything.',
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
      uk = 'Проехать 200–250 км/ч: проверить перенос TerrainBlock и отсутствие длительных пустых участков.',
      en = 'Drive at 200–250 km/h: check TerrainBlock movement and make sure long bare patches do not appear.',
    },
    {
      uk = 'Если меняешь плотность травы в настройках, проверить выключение и повторное включение.',
      en = 'If changing grass density in settings, check turning it off and back on.',
    },
  },
  unchanged = {
    uk = 'Региональные модели, наборы травы и палитра в этой сборке не менялись.',
    en = 'Regional grass models, climate sets and the palette are unchanged in this build.',
  },
}
