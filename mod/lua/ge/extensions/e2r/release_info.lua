-- The text shown by the standalone BeamNG HUD app. Keep this synchronized with each test build.
return {
  version = '0.2-dev',
  build = 'dev-surface-probe-1',
  status = {
    uk = 'Тестовая сборка: диагностика физического материала контакта каждого колеса.',
    en = 'Development test build: live physics contact material probe for each wheel.',
  },
  changes = {
    {uk = 'Добавлено отдельное UI-приложение EarthNG Surface Probe.', en = 'Added the separate EarthNG Surface Probe UI app.'},
    {uk = 'Старые Sun Debug файлы удаляются при сборке из установленного ZIP.', en = 'Obsolete Sun Debug files are purged when rebuilding from the installed ZIP baseline.'},
  },
  checks = {
    {uk = 'Добавьте EarthNG Surface Probe через меню UI Apps и проверьте названия материалов под колёсами.', en = 'Add EarthNG Surface Probe from the UI Apps menu and check wheel contact material names.'},
  },
  unchanged = {
    uk = 'Материалы дорог и геометрия не изменялись.',
    en = 'Road materials and geometry are unchanged.',
  },
}
