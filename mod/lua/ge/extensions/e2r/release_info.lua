-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-hud-modinfo-09',
  status = {
    uk = 'MOD INFO вынесен в отдельное приложение BeamNG HUD Apps. Добавьте его вручную в раскладку HUD; оно не зависит от радара или ImGui-окон EarthNG.',
    en = 'MOD INFO is now a standalone BeamNG HUD App. Add it manually to the HUD layout; it does not depend on the radar or EarthNG ImGui windows.',
  },
  changes = {
    {
      uk = 'Создано отдельное приложение HUD с названием EarthNG MOD INFO и категорией Debug.',
      en = 'Created a standalone HUD app named EarthNG MOD INFO in the Debug category.',
    },
    {
      uk = 'Приложение получает версию, изменения, текущие тесты и диагностику переноса TerrainBlock через отдельное событие Lua → UI.',
      en = 'The app receives build info, changes, current tests and TerrainBlock move diagnostics through a dedicated Lua-to-UI event.',
    },
    {
      uk = 'Старое встроенное окно MOD INFO убрано из игрового HUD, чтобы не зависеть от окна радара.',
      en = 'The old embedded MOD INFO window was removed from the driving HUD so the panel is independent of the radar window.',
    },
  },
  checks = {
    {
      uk = 'Откройте настройки HUD Apps, добавьте приложение «EarthNG MOD INFO» из категории Debug и убедитесь, что оно появляется.',
      en = 'Open HUD Apps, add “EarthNG MOD INFO” from the Debug category and verify it appears.',
    },
    {
      uk = 'Отключите или удалите радар: MOD INFO должен продолжить отображаться и обновлять данные.',
      en = 'Disable or remove the radar: MOD INFO must remain visible and continue updating.',
    },
    {
      uk = 'Проверьте, что отображаются Build ID, изменения, список тестов и диагностика после переноса TerrainBlock.',
      en = 'Verify the Build ID, changes, test checklist and TerrainBlock move diagnostics are displayed.',
    },
  },
  unchanged = {
    uk = 'Это отдельный HUD App, а не автоматическое окно. Он не включает и не отключает радар. Система травы и её временный TSStatic-слой в этой сборке не менялись.',
    en = 'This is a standalone HUD App, not an automatic window. It does not enable or disable the radar. The grass system and its temporary TSStatic layer are unchanged in this build.',
  },
}