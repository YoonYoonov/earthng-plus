-- The text shown by the in-game MOD INFO panel. Update this file for each test build.
-- Keep the build id unique so the player can identify the exact package they installed.
return {
  version = '0.2',
  build = '0.2-turf-investigation-03',
  status = {
    uk = 'Панель MOD INFO теперь выводится отдельным окном. Исчезновение травы пока НЕ исправлено: предыдущий перенос in-place не изменил симптом, причина исследуется.',
    en = 'MOD INFO is now a separate visible window. Grass disappearance is NOT fixed yet: the previous in-place move did not change the symptom; the cause is under investigation.',
  },
  changes = {
    {
      uk = 'MOD INFO вынесен в отдельное окно HUD: оно открыто по умолчанию, его можно свернуть, развернуть или скрыть с кнопкой восстановления.',
      en = 'MOD INFO is now a separate HUD window, visible by default and can be collapsed, expanded or hidden with a restore tab.',
    },
    {
      uk = 'Предыдущий move:in-place не устранил исчезновение травы. Не выдаём его за исправление.',
      en = 'The previous move:in-place change did not stop grass disappearing. It is not being presented as a fix.',
    },
    {
      uk = 'Следующий этап: выяснить, сбрасывает ли GroundCover сам setPosition TerrainBlock, и подготовить безопасное удержание старого видимого покрытия до появления нового.',
      en = 'Next: determine whether TerrainBlock setPosition itself invalidates GroundCover, then implement a safe visible-cover handoff.',
    },
  },
  checks = {
    {
      uk = 'Проверить, что окно MOD INFO видно при начале поездки, находится отдельно от радара и открывается/сворачивается/скрывается.',
      en = 'Verify MOD INFO appears when driving, stays separate from the radar, and can be expanded, collapsed and hidden.',
    },
    {
      uk = 'Повторить участок, где трава исчезает: 80 км/ч на протяжении 1–2 км. Зафиксировать момент исчезновения относительно переноса TerrainBlock.',
      en = 'Repeat the trigger: 80 km/h for 1–2 km. Note whether the grass disappears exactly when TerrainBlock moves.',
    },
    {
      uk = 'Проверить также 180–250 км/ч; дальность и плотность травы не менять.',
      en = 'Also test 180–250 km/h; do not change grass draw distance or density.',
    },
  },
  unchanged = {
    uk = 'В этой сборке не менялись дальность прорисовки, плотность, региональные модели, климатические наборы и палитра. Исправление исчезновения ещё не подтверждено.',
    en = 'Draw distance, density, regional models, climate sets and palette are unchanged. The disappearance issue is not yet fixed.',
  },
}