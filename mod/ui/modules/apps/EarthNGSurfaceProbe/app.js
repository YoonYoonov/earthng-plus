// Temporary read-only overlay: reports the physics material IDs touching each wheel.
angular.module('beamng.apps')
.directive('earthngSurfaceProbe', [function () {
  var CSS = [
    '.e2rsp{width:100%;height:100%;display:flex;flex-direction:column;box-sizing:border-box;',
    'padding:.55em .7em;background:rgba(0,0,0,.72);border-radius:4px;color:#fff;',
    'font:13px/1.35 "Overpass",var(--fnt-defs,sans-serif);overflow:hidden}',
    '.e2rsp-head{display:flex;align-items:center;gap:.5em;padding-bottom:.35em;',
    'border-bottom:2px solid #ff6600;font-weight:800;letter-spacing:.04em}',
    '.e2rsp-state{margin-left:auto;color:rgba(255,255,255,.55);font-size:.82em;font-weight:400}',
    '.e2rsp-row{display:flex;align-items:baseline;gap:.5em;padding:.3em 0;',
    'border-bottom:1px solid rgba(255,255,255,.08);min-width:0}',
    '.e2rsp-wheel{width:2.5em;flex:0 0 2.5em;color:#ffb380;font-weight:700}',
    '.e2rsp-name{flex:1 1 auto;min-width:0;overflow-wrap:anywhere}',
    '.e2rsp-id{flex:0 0 auto;color:rgba(255,255,255,.55);font:11px "Overpass Mono","Noto Sans Mono",monospace}',
    '.e2rsp-empty{padding:.65em 0;color:rgba(255,255,255,.65)}'
  ].join('');
  return {
    template: '<div class="bngApp e2rsp"><style>' + CSS + '</style>' +
      '<div class="e2rsp-head"><span>Surface under wheels</span><span class="e2rsp-state" ng-bind="state"></span></div>' +
      '<div ng-if="!data || !data.wheels || !data.wheels.length" class="e2rsp-empty">Waiting for wheel contact data…</div>' +
      '<div ng-repeat="wheel in data.wheels track by wheel.index" class="e2rsp-row">' +
      '<span class="e2rsp-wheel">{{labels[wheel.index] || ("W" + wheel.index)}}</span>' +
      '<span class="e2rsp-name">{{wheel.grounded ? (wheel.name1 || "Unknown material") : "No contact"}}</span>' +
      '<span class="e2rsp-id">ID {{wheel.id1}}</span>' +
      '</div></div>',
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope) {
      scope.data = null;
      scope.state = 'waiting';
      scope.labels = {0: 'FL', 1: 'FR', 2: 'RL', 3: 'RR'};
      scope.$on('EarthNGSurfaceProbe', function (event, payload) {
        scope.$evalAsync(function () {
          scope.data = payload || null;
          scope.state = payload && payload.wheels && payload.wheels.length ? 'live' : 'no data';
        });
      });
    }
  };
}]);
