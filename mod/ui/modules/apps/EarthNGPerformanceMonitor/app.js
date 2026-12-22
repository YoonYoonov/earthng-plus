// EarthNG Performance Monitor: lightweight HUD and repeatable test recorder.
angular.module('beamng.apps')
.directive('earthngPerformanceMonitor', [function () {
  var CSS = [
    '.epm{width:100%;height:100%;display:flex;flex-direction:column;box-sizing:border-box;',
    'padding:10px 12px;background:rgba(10,15,22,.96);border-radius:5px;color:#edf2f7;',
    'font:12px/1.4 Roboto,Arial,sans-serif;overflow:auto}',
    '.epm *{box-sizing:border-box}.epm-head{display:flex;align-items:center;gap:8px;',
    'padding-bottom:8px;border-bottom:2px solid #ff8b42;font-weight:800;letter-spacing:.06em}',
    '.epm-status{margin-left:auto;color:#9bd7a8;font-size:10px}.epm-tabs{display:flex;gap:5px;margin:8px 0}',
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
    '.epm-warn{color:#f0c27b}'
  ].join('');

  return {
    template: '<div class="bngApp epm"><style>' + CSS + '</style>' +
      '<div class="epm-head"><span>EARTHNG PERFORMANCE MONITOR</span><span class="epm-status">{{statusText}}</span></div>' +
      '<div class="epm-tabs"><button ng-class="{active:tab===\'test\'}" ng-click="tab=\'test\'">Testing</button>' +
      '<button ng-class="{active:tab===\'guide\'}" ng-click="tab=\'guide\'">Instructions</button></div>' +
      '<div ng-if="tab===\'test\'">' +
        '<div class="epm-section">Live · game-loop timing</div>' +
        '<div class="epm-grid">' +
          '<div class="epm-stat"><small>Average FPS</small><b>{{number(live.averageFps,1)}}</b></div>' +
          '<div class="epm-stat"><small>1% low</small><b>{{number(live.onePercentLow,1)}}</b></div>' +
          '<div class="epm-stat"><small>Average frame</small><b>{{number(live.averageFrameMs,2)}} ms</b></div>' +
          '<div class="epm-stat"><small>P95 / P99</small><b>{{number(live.p95FrameMs,1)}} / {{number(live.p99FrameMs,1)}}</b></div>' +
          '<div class="epm-stat"><small>Frames in window</small><b>{{live.frames || 0}}</b></div>' +
          '<div class="epm-stat"><small>Stutters over 50 ms</small><b>{{live.stuttersOver50ms || 0}}</b></div>' +
        '</div>' +
        '<div class="epm-section">Test metadata</div>' +
        '<div class="epm-form">' +
          '<label>Route / test track<input ng-model="meta.route" placeholder="e.g. Kyiv ring road"></label>' +
          '<label>Run mode<select ng-model="meta.mode"><option value="warm">Warm / primary</option><option value="cold">Cold / first load</option></select></label>' +
          '<label>Repeat number<input ng-model="meta.repeat" placeholder="1 / 2 / 3"></label>' +
          '<label>EarthNG version<input ng-model="meta.earthngVersion" placeholder="0.2"></label>' +
          '<label>Git commit<input ng-model="meta.gitCommit" placeholder="commit hash, if known"></label>' +
          '<label>BeamNG version<input ng-model="meta.beamngVersion" placeholder="e.g. 0.40.x"></label>' +
          '<label>Vehicle<input ng-model="meta.vehicle" placeholder="vehicle / config"></label>' +
          '<label>Location / map area<input ng-model="meta.location" placeholder="city / region"></label>' +
          '<label>Resolution<input ng-model="meta.resolution" placeholder="1920x1080"></label>' +
          '<label>Graphics preset<input ng-model="meta.graphics" placeholder="Ultra / custom"></label>' +
          '<label>Weather / time<input ng-model="meta.weather" placeholder="clear / noon"></label>' +
          '<label>Traffic<input ng-model="meta.traffic" placeholder="off / count"></label>' +
          '<label>Output directory<input ng-model="meta.outputDirectory" placeholder="Default: Desktop\\EarthNG_Performance_Logs"></label>' +
        '</div>' +
        '<div class="epm-actions"><button class="start" ng-click="start()" ng-disabled="recording">Start recording</button>' +
          '<button class="stop" ng-click="stop()" ng-disabled="!recording">Stop & save JSON</button></div>' +
        '<div class="epm-note">The monitor measures BeamNG GE onUpdate timing. This is not GPU frame time. Leave unknown fields blank.</div>' +
        '<div class="epm-file" ng-if="file">Saved: {{file}}</div>' +
        '<div class="epm-note epm-warn" ng-if="error">{{error}}</div>' +
      '</div>' +
      '<div class="epm-instructions" ng-if="tab===\'guide\'"><div class="epm-section">Repeatable warm test</div><ol>' +
        '<li>Keep the same map area, route, vehicle/configuration, resolution, graphics, weather, time of day and traffic.</li>' +
        '<li>Load the location and drive the route once without recording. This is the warm-up pass; keep the cache.</li>' +
        '<li>Start recording immediately before the measured route. Stop after the route ends.</li>' +
        '<li>Repeat three measured runs with the same conditions. Set repeat to 1, 2 and 3. Compare the median results.</li>' +
        '<li>Do not clear the cache for the primary warm test. Cold first-load tests are separate and use mode Cold.</li>' +
        '<li>Keep every JSON file. The monitor creates a new timestamped file and never overwrites an earlier run.</li>' +
        '</ol><div class="epm-section">What is recorded</div><p>Average FPS, 1% low, average frame time, P50/P95/P99, maximum frame time, stutters above 33.3/50/100 ms, a 0.25-second time series and Lua heap samples.</p>' +
        '<p class="epm-warn">GPU frame time, CPU/GPU utilization and system RAM are not claimed by this first version. FPS is derived from the game-loop update delta.</p>' +
        '<p>Default output: Desktop\\EarthNG_Performance_Logs. If saving fails, the monitor tries available Documents folders. You can enter another writable folder in Output directory.</p></div>' +
      '</div>',
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope) {
      scope.tab = 'test';
      scope.live = {};
      scope.recording = false;
      scope.file = null;
      scope.error = '';
      scope.meta = {
        route: '', mode: 'warm', repeat: '', earthngVersion: '0.2', gitCommit: '',
        beamngVersion: '', vehicle: '', location: '', resolution: '', graphics: '',
        weather: '', traffic: '', outputDirectory: ''
      };
      scope.number = function (value, digits) {
        var n = Number(value);
        return isFinite(n) ? n.toFixed(digits) : 'n/a';
      };
      scope.statusText = 'WAITING';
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
          scope.statusText = (payload.status || 'waiting').toUpperCase();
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
