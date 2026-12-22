// EarthNG Performance Monitor: lightweight HUD and repeatable test recorder.
angular.module('beamng.apps')
.directive('earthngPerformanceMonitor', [function () {
  var CSS = [
    '.epm{width:100%;height:100%;display:flex;flex-direction:column;box-sizing:border-box;',
    'padding:10px 12px;background:rgba(10,15,22,.96);border-radius:5px;color:#edf2f7;',
    'font:12px/1.4 Roboto,Arial,sans-serif;overflow:auto}',
    '.epm *{box-sizing:border-box}.epm-head{display:flex;align-items:center;gap:8px;',
    'padding-bottom:8px;border-bottom:2px solid #ff8b42;font-weight:800;letter-spacing:.06em}',
    '.epm-status{margin-left:auto;color:#9bd7a8;font-size:10px}.epm-head button{border:1px solid #566170;border-radius:3px;padding:4px 8px;background:#202b38;color:#edf2f7;font:inherit;cursor:pointer;white-space:nowrap}.epm-tabs{display:flex;gap:5px;margin:8px 0}',
    '.epm-tabs button,.epm-actions button{border:1px solid #566170;border-radius:3px;padding:5px 9px;',
    'background:#202b38;color:#edf2f7;font:inherit;cursor:pointer}.epm-tabs button.active{border-color:#ff8b42}',
    '.epm-section{margin:8px 0 5px;color:#91b9df;font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase}',
    '.epm-grid{display:grid;grid-template-columns:1fr 1fr;gap:5px 12px}',
    '.epm-stat{padding:6px 8px;background:rgba(255,255,255,.055);border-radius:3px}',
    '.epm-stat small{display:block;color:#aab7c5;font-size:10px}.epm-stat b{font:700 18px "Noto Sans Mono",monospace}',
    '.epm-form{display:grid;grid-template-columns:1fr 1fr;gap:6px 8px}.epm-form label{display:flex;flex-direction:column;gap:2px;color:#aab7c5;font-size:10px}',
    '.epm-form input,.epm-form select{width:100%;min-width:0;padding:5px 6px;border:1px solid #536171;border-radius:3px;',
    'background:#111923;color:#edf2f7;font:12px Roboto,Arial,sans-serif}',
    '.epm-actions{display:flex;gap:8px;margin-top:9px}.epm-actions button:disabled{opacity:.4;cursor:default}',
    '.epm-actions .start{border-color:#4f9e69;background:#21432f}.epm-actions .stop{border-color:#bd6657;background:#512b29}',
    '.epm-note{margin-top:7px;color:#9caaba;font-size:10px;overflow-wrap:anywhere}',
    '.epm-instructions{padding:3px 2px;color:#d4dde7}.epm-instructions li{margin:0 0 7px}',
    '.epm-file{margin-top:7px;padding:7px;background:rgba(255,255,255,.06);overflow-wrap:anywhere;color:#a9d9b2}',
    '.epm-warn{color:#f0c27b}.epm.epm-collapsed{height:auto!important;min-height:0!important;overflow:hidden}'
  ].join('');

  return {
    template: '<div class="bngApp epm" ng-class="{\'epm-collapsed\':collapsed}"><style>' + CSS + '</style>' +
      '<div class="epm-head"><span>МОНИТОР ПРОИЗВОДИТЕЛЬНОСТИ EARTHNG</span><span class="epm-status">{{statusText}}</span><button ng-click="collapsed=!collapsed">{{collapsed ? \'Развернуть\' : \'Свернуть\'}}</button></div>' +
      '<div ng-if="!collapsed">' +
      '<div class="epm-tabs"><button ng-class="{active:tab===\'test\'}" ng-click="tab=\'test\'">Тестирование</button>' +
      '<button ng-class="{active:tab===\'guide\'}" ng-click="tab=\'guide\'">Инструкция</button></div>' +
      '<div ng-if="tab===\'test\'">' +
        '<div class="epm-section">Текущие показатели · время игрового цикла</div>' +
        '<div class="epm-grid">' +
          '<div class="epm-stat"><small>Средний FPS</small><b>{{number(live.averageFps,1)}}</b></div>' +
          '<div class="epm-stat"><small>Минимум 1%</small><b>{{number(live.onePercentLow,1)}}</b></div>' +
          '<div class="epm-stat"><small>Среднее время кадра</small><b>{{number(live.averageFrameMs,2)}} ms</b></div>' +
          '<div class="epm-stat"><small>P95 / P99</small><b>{{number(live.p95FrameMs,1)}} / {{number(live.p99FrameMs,1)}}</b></div>' +
          '<div class="epm-stat"><small>Кадров в окне</small><b>{{live.frames || 0}}</b></div>' +
          '<div class="epm-stat"><small>Задержки свыше 50 мс</small><b>{{live.stuttersOver50ms || 0}}</b></div>' +
        '</div>' +
        '<div class="epm-section">Параметры теста</div>' +
        '<div class="epm-form">' +
          '<label>Маршрут / участок теста<input ng-model="meta.route" placeholder="например, кольцевая дорога"></label>' +
          '<label>Режим запуска<select ng-model="meta.mode"><option value="warm">Прогретый / основной</option><option value="cold">Холодный / первая загрузка</option></select></label>' +
          '<label>Номер повтора<input ng-model="meta.repeat" placeholder="1 / 2 / 3"></label>' +
          '<label>Версия EarthNG<input ng-model="meta.earthngVersion" placeholder="0.2"></label>' +
          '<label>Коммит Git<input ng-model="meta.gitCommit" placeholder="хеш коммита, если известен"></label>' +
          '<label>Версия BeamNG<input ng-model="meta.beamngVersion" placeholder="например, 0.40.x"></label>' +
          '<label>Автомобиль<input ng-model="meta.vehicle" placeholder="модель / конфигурация"></label>' +
          '<label>Место / область карты<input ng-model="meta.location" placeholder="город / регион"></label>' +
          '<label>Разрешение<input ng-model="meta.resolution" placeholder="1920x1080"></label>' +
          '<label>Настройки графики<input ng-model="meta.graphics" placeholder="Ультра / пользовательские"></label>' +
          '<label>Погода / время суток<input ng-model="meta.weather" placeholder="ясно / полдень"></label>' +
          '<label>Трафик<input ng-model="meta.traffic" placeholder="выключен / количество"></label>' +
        '</div>' +
        '<div class="epm-actions"><button class="start" ng-click="start()" ng-disabled="recording">Начать запись</button>' +
          '<button class="stop" ng-click="stop()" ng-disabled="!recording">Остановить и сохранить JSON</button></div>' +
        '<div class="epm-note">Монитор измеряет время обновления игрового цикла BeamNG (GE onUpdate). Это не время рендеринга GPU. Неизвестные поля можно оставить пустыми. JSON сохраняется в settings/earthng/performance внутри пользовательской папки BeamNG.</div>' +
        '<div class="epm-file" ng-if="file">Сохранено: {{file}}</div>' +
        '<div class="epm-note epm-warn" ng-if="error">{{error}}</div>' +
      '</div>' +
      '<div class="epm-instructions" ng-if="tab===\'guide\'"><div class="epm-section">Повторяемый тест на прогретой игре</div><ol>' +
        '<li>Во всех запусках сохраняйте одинаковые область карты, маршрут, автомобиль и его конфигурацию, разрешение, настройки графики, погоду, время суток и трафик.</li>' +
        '<li>Загрузите нужную область и один раз проедьте маршрут без записи. Это прогревочный заезд. Не очищайте кэш.</li>' +
        '<li>Включите запись непосредственно перед измеряемым заездом. Остановите её сразу после завершения маршрута.</li>' +
        '<li>Выполните три измеряемых заезда в одинаковых условиях. Укажите номера повторов 1, 2 и 3. Для сравнения используйте медианные результаты.</li>' +
        '<li>Для основного теста на прогретой игре не очищайте кэш. Тесты первой холодной загрузки проводите отдельно, выбрав режим «Холодный».</li>' +
        '<li>Сохраняйте все JSON-файлы. Для каждого запуска создаётся новый файл с датой и временем, предыдущие отчёты не перезаписываются.</li>' +
        '</ol><div class="epm-section">Какие данные записываются</div><p>Средний FPS, показатель 1% low, среднее и максимальное время кадра, P50/P95/P99, задержки свыше 33,3/50/100 мс, временной ряд с интервалом 0,25 секунды и замеры памяти Lua.</p>' +
        '<p class="epm-warn">Эта версия не измеряет время кадра GPU, загрузку CPU/GPU и системную оперативную память. FPS рассчитывается по интервалу обновления игрового цикла.</p>' +
        '<p>Отчёты сохраняются через штатную систему файлов BeamNG в пользовательскую папку: settings/earthng/performance. Каталог создаётся средствами игры.</p></div>' +
      '</div>' +
      '</div>',
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope) {
      scope.tab = 'test';
      scope.collapsed = false;
      scope.live = {};
      scope.recording = false;
      scope.file = null;
      scope.error = '';
      scope.meta = {
        route: '', mode: 'warm', repeat: '', earthngVersion: '0.2', gitCommit: '',
        beamngVersion: '', vehicle: '', location: '', resolution: '', graphics: '',
        weather: '', traffic: ''
      };
      scope.number = function (value, digits) {
        var n = Number(value);
        return isFinite(n) ? n.toFixed(digits) : 'n/a';
      };
      scope.statusText = 'ОЖИДАНИЕ';
      scope.start = function () {
        scope.error = '';
        var payload = JSON.stringify(scope.meta);
        bngApi.engineLua('extensions.e2r_performance_monitor.start(' + JSON.stringify(payload) + ')');
      };
      scope.stop = function () {
        scope.error = '';
        var payload = JSON.stringify(scope.meta);
        bngApi.engineLua('extensions.e2r_performance_monitor.stop(' + JSON.stringify(payload) + ')');
      };
      scope.$on('EarthNGPerformanceMonitorUpdate', function (event, payload) {
        scope.$evalAsync(function () {
          payload = payload || {};
          scope.live = payload.live || {};
          scope.recording = payload.recording === true;
          scope.statusText = ({ready: 'ГОТОВ', recording: 'ИДЁТ ЗАПИСЬ', saving: 'СОХРАНЕНИЕ', saved: 'СОХРАНЕНО', 'save failed': 'ОШИБКА СОХРАНЕНИЯ'})[payload.status] || 'ОЖИДАНИЕ';
          scope.file = payload.file || scope.file;
          if (payload.error) scope.error = payload.error;
        });
      });
      bngApi.engineLua('extensions.e2r_performance_monitor.setVisible(true)');
      scope.$on('$destroy', function () {
        bngApi.engineLua('extensions.e2r_performance_monitor.setVisible(false)');
      });
    }
  };
}]);
