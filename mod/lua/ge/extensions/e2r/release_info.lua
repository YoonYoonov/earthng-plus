-- The text shown by the standalone BeamNG HUD app. Keep it synchronized with each test build.
return {
  version = '0.2',
  build = '0.2-groundcover-core-18',
  status = {
    uk = 'Удалён неработающий TSStatic handoff. MOD INFO теперь читает штатные счётчики рендера BeamNG GroundCover; основной перенос TerrainBlock пока не изменён и требует отдельной проверки.',
    en = 'Removed the ineffective TSStatic handoff. MOD INFO now reads native BeamNG GroundCover render counters; the TerrainBlock handoff itself remains unchanged pending a targeted fix.',
  },
  changes = {
    {
      uk = 'Полностью удалён временный TSStatic handoff, который зависел от патчей генератора и не управлял штатными ячейками GroundCover.',
      en = 'Removed the temporary TSStatic handoff, which depended on generator patches and did not control native GroundCover cells.',
    },
    {
      uk = 'Добавлены реальные счётчики GroundCover: отрисованные ячейки, билборды, пакеты и инстансные формы.',
      en = 'Added native GroundCover counters: rendered cells, billboards, batches, and instanced shapes.',
    },
    {
      uk = 'Прокрутка и перетаскивание EarthNG MOD INFO не менялись.',
      en = 'EarthNG MOD INFO scrolling and dragging were left unchanged.',
    },
  },
  checks = {
    {
      uk = 'Проверьте, что четыре счётчика GroundCover читаются и меняются при движении камеры.',
      en = 'Verify that all four native GroundCover counters are readable and update as the camera moves.',
    },
    {
      uk = 'Во время исчезновения травы сравните renderedCells и renderedBillboards до, во время и после переноса TerrainBlock.',
      en = 'Compare renderedCells and renderedBillboards before, during, and after a TerrainBlock move when the grass disappears.',
    },
    {
      uk = 'Прокрутка MOD INFO должна продолжать работать.',
      en = 'MOD INFO scrolling should continue to work.',
    },
  },
  unchanged = {
    uk = 'Страховочный TSStatic-слой предварительно собирает исходные патчи в радиусе 256 м, но создаёт видимые объекты только в пределах прежнего grassM и ближнего кольца. Дальность прорисовки не увеличивается.',
    en = 'The TSStatic safety layer is limited to a 48 m radius around the camera. Its reserve uses the existing grassM and does not increase draw distance.',
  },
}
