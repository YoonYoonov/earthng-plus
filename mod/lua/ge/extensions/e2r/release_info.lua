-- The text shown by the standalone BeamNG HUD app. Keep this synchronized with each test build.
return {
  version = '0.2-dev',
  build = 'DEV-INSTALL-CHECK-20261218-B',
  status = {
    uk = 'КОНТРОЛЬНАЯ DEV-СБОРКА: если видите эту надпись, новая версия действительно загружена.',
    en = 'DEV INSTALL CHECK: seeing this message confirms the updated build is loaded.',
  },
  changes = {
    {uk = 'Добавлен контрольный маркер установки DEV-INSTALL-CHECK-20261218-B.', en = 'Added unmistakable install marker DEV-INSTALL-CHECK-20261218-B.'},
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
