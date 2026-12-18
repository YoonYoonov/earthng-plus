-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-turf-guard-10',
  status = {
    uk = 'Повернуто штатне пересоздання TerrainBlock. На час першого заповнення та перенесення поруч із камерою працює тимчасовий TSStatic-шар, доки GroundCover не відновиться.',
    en = 'Restored the established TerrainBlock reload path. A nearby temporary TSStatic layer bridges initial GroundCover population and later terrain moves.',
  },
  changes = {
    {
      uk = 'Прибрано неперевірене переміщення прихованого TerrainBlock через setPosition із ручним переписуванням усіх чанків.',
      en = 'Removed the unverified hidden TerrainBlock setPosition move with manual full-chunk rewriting.',
    },
    {
      uk = 'Страховий TSStatic-шар тепер працює, поки не з’явиться базове коротке GroundCover, а також під час перенесення блока і ще чотири секунди після нього.',
      en = 'The TSStatic safety layer now stays active until base short-grass GroundCover exists, and during terrain moves plus four seconds afterward.',
    },
    {
      uk = 'MOD INFO має окрему прокручувану область для всього тексту та тестового списку.',
      en = 'MOD INFO now has a dedicated scrollable content area for the full text and test checklist.',
    },
  },
  checks = {
    {
      uk = 'Після появи в світі перевірте, що трава є одразу біля машини, а не лише після руху.',
      en = 'After spawning, verify grass is visible around the vehicle immediately, without needing to drive first.',
    },
    {
      uk = 'Проїдьте 1–2 км на швидкості 40, 80 і 180+ км/год. Повного зникнення трави бути не повинно.',
      en = 'Drive 1–2 km at 40, 80 and 180+ km/h. The grass should never disappear completely.',
    },
    {
      uk = 'Перевірте, що страховий шар зникає лише після появи базового GroundCover.',
      en = 'Verify the safety layer retires only after base GroundCover is present.',
    },
    {
      uk = 'У редакторі HUD Apps змініть розмір і положення EarthNG MOD INFO; прокрутіть список до кінця.',
      en = 'In the HUD Apps editor, resize and move EarthNG MOD INFO; scroll its content to the bottom.',
    },
  },
  unchanged = {
    uk = 'Страховий TSStatic-шар обмежений ближней зоной вокруг камеры и не увеличивает дальность прорисовки GroundCover.',
    en = 'The TSStatic safety layer is limited to the nearby camera area and does not increase GroundCover draw distance.',
  },
}
