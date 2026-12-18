-- The text shown by the in-game MOD INFO panel. Update this file for each test build.
-- Keep the build id unique so the player can identify the exact package they installed.
return {
  version = '0.2',
  build = '0.2-turf-fallback-08',
  status = {
    uk = 'Добавлен временный страховочный слой TSStatic: он подготавливается до переноса TerrainBlock и остаётся минимум на 4 секунды после завершения обновления нового участка. Это экспериментальная реализация, требуется проверка в BeamNG.',
    en = 'A temporary TSStatic safety carpet is added: it is prepared before TerrainBlock moves and stays for at least 4 seconds after the new patch finishes. This is experimental and needs an in-game BeamNG test.',
  },
  changes = {
    {
      uk = 'Перед переносом TerrainBlock ближайшие участки травы дублируются в виде TSStatic-купин без коллизии. Они не зависят от GroundCover и не должны исчезать вместе с его billboard cells.',
      en = 'Before TerrainBlock moves, nearby grass patches are duplicated as collision-free TSStatic tufts. They do not depend on GroundCover and should survive its billboard-cell rebuild.',
    },
    {
      uk = 'Временный слой обновляется вокруг машины каждые 0,75 секунды и сохраняется минимум 4 секунды после переноса.',
      en = 'The temporary layer refreshes around the vehicle every 0.75 seconds and stays for at least 4 seconds after the move.',
    },
    {
      uk = 'В MOD INFO добавлена диагностика: активен ли страховочный слой и сколько временных участков он удерживает.',
      en = 'MOD INFO now reports whether the safety layer is active and how many temporary patches it holds.',
    },
  },
  checks = {
    {
      uk = 'Убедиться, что MOD INFO показывает «страховочная трава активна» и ненулевое количество временных участков до и после переноса.',
      en = 'Verify MOD INFO reports fallback grass active and a nonzero temporary-patch count before/after a move.',
    },
    {
      uk = 'Проехать 1–2 км на скорости 80 км/ч: трава не должна полностью исчезать ни на секунду. Особенно проверить момент переноса TerrainBlock.',
      en = 'Drive at 80 km/h for 1–2 km: grass must not disappear completely, even briefly. Watch the TerrainBlock move.',
    },
    {
      uk = 'Проверить скорость 180–250 км/ч и отметить, нет ли сильных просадок FPS или чрезмерно плотного временного слоя.',
      en = 'Test 180–250 km/h and watch for major FPS drops or an overly dense temporary double layer.',
    },
  },
  unchanged = {
    uk = 'Дальность прорисовки и плотность GroundCover не увеличивались. Региональные модели, климатические наборы и палитра не менялись. Временный TSStatic-слой ограничен радиусом 48 м и 600 участками.',
    en = 'GroundCover draw distance and density are unchanged. Regional models, climate sets and palette are untouched. The temporary TSStatic layer is limited to a 48 m radius and 600 patches.',
  },
}