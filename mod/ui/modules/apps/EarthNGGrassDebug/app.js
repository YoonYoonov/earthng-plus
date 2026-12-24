// Separate, hideable HUD app for GroundCover and grass-streaming diagnostics.
angular.module('beamng.apps')
.directive('earthngGrassDebug', [function () {
  var CSS = [
    '.egd{width:100%;height:100%;display:flex;flex-direction:column;box-sizing:border-box;',
    'padding:9px 11px;background:rgba(13,18,25,.94);border-radius:4px;color:#e9edf2;',
    'font:12px/1.4 Roboto,Arial,sans-serif;overflow:auto}',
    '.egd *{box-sizing:border-box}',
    '.egd-head{display:flex;align-items:center;gap:8px;padding-bottom:7px;',
    'border-bottom:2px solid #79b96b;font-weight:800;letter-spacing:.06em}',
    '.egd-state{margin-left:auto;color:#91caff;font-size:10px;font-weight:500}',
    '.egd-section{margin-top:9px;color:#91caff;font-size:10px;font-weight:800;',
    'letter-spacing:.09em;text-transform:uppercase}',
    '.egd-grid{display:grid;grid-template-columns:1fr auto;gap:4px 12px;margin-top:5px}',
    '.egd-label{color:#aeb9c5;min-width:0}',
    '.egd-value{color:#f3f6f9;text-align:right;font-family:"Noto Sans Mono",monospace;',
    'overflow-wrap:anywhere}',
    '.egd-warn{color:#e8c17b}.egd-good{color:#8ce0a4}.egd-error{color:#ff987e}',
    '.egd-foot{margin-top:9px;padding-top:7px;border-top:1px solid rgba(255,255,255,.1);',
    'color:#8e9ba9;font-size:10px;overflow-wrap:anywhere}',
    '.egd-empty{padding:10px 0;color:#e8c17b}'
  ].join('');

  return {
    template: '<div class="bngApp egd"><style>' + CSS + '</style>' +
      '<div class="egd-head"><span>EARTHNG GRASS DEBUG</span>' +
        '<span class="egd-state" ng-class="live ? \'egd-good\' : \'egd-warn\'">{{live ? "LIVE" : "WAITING"}}</span></div>' +
      '<div ng-if="!info" class="egd-empty">Waiting for GroundCover diagnostics…</div>' +
      '<div ng-if="info">' +
        '<div class="egd-section">GroundCover · last frame</div>' +
        '<div class="egd-grid">' +
          '<span class="egd-label">Rendered cells</span><b class="egd-value">{{value(info.groundCover.cells)}}</b>' +
          '<span class="egd-label">Billboards</span><b class="egd-value">{{value(info.groundCover.billboards)}}</b>' +
          '<span class="egd-label">Draw batches</span><b class="egd-value">{{value(info.groundCover.batches)}}</b>' +
          '<span class="egd-label">Instanced shapes</span><b class="egd-value">{{value(info.groundCover.shapes)}}</b>' +
        '</div>' +
        '<div class="egd-section">TerrainBlock & streaming</div>' +
        '<div class="egd-grid">' +
          '<span class="egd-label">TerrainBlock</span><b class="egd-value" ng-class="info.diag.blockPresent ? \'egd-good\' : \'egd-warn\'">{{info.diag.blockPresent ? "present" : "missing"}}</b>' +
          '<span class="egd-label">Block position</span><b class="egd-value">{{info.diag.blockX == null ? "n/a" : (info.diag.blockX + ", " + info.diag.blockY)}}</b>' +
          '<span class="egd-label">Vehicle speed</span><b class="egd-value">{{info.diag.speedKmh | number:1}} km/h</b>' +
          '<span class="egd-label">Chunk queue</span><b class="egd-value">{{info.diag.patchRemaining}} / {{info.diag.patchTotal}}</b>' +
          '<span class="egd-label">Chunks processed</span><b class="egd-value">{{info.diag.patchChunksDone}}</b>' +
          '<span class="egd-label">Grid refresh calls</span><b class="egd-value">{{info.diag.updateGridCalls}}</b>' +
          '<span class="egd-label">Post-apply calls</span><b class="egd-value">{{info.diag.postApplyCalls}}</b>' +
          '<span class="egd-label">Refresh queued</span><b class="egd-value">{{info.diag.refreshQueued}}</b>' +
        '</div>' +
        '<div class="egd-section">GroundCover objects</div>' +
        '<div class="egd-grid">' +
          '<span class="egd-label">Objects / pending</span><b class="egd-value">{{info.diag.covers}} / {{info.diag.coversLeft}}</b>' +
          '<span class="egd-label">Work active</span><b class="egd-value">{{info.diag.workActive ? "yes" : "no"}}</b>' +
          '<span class="egd-label">Patch active</span><b class="egd-value">{{info.diag.patchActive ? "yes" : "no"}}</b>' +
          '<span class="egd-label">Stale / still</span><b class="egd-value">{{info.diag.stale ? "yes" : "no"}} / {{info.diag.still ? "yes" : "no"}}</b>' +
        '</div>' +
        '<div class="egd-section">Last terrain move</div>' +
        '<div class="egd-grid">' +
          '<span class="egd-label">Kind / phase</span><b class="egd-value">{{info.move ? (info.move.kind + " / " + info.move.phase) : "not recorded"}}</b>' +
          '<span class="egd-label">Chunks committed</span><b class="egd-value">{{info.move ? (info.move.completedChunks + " / " + info.move.chunks) : "n/a"}}</b>' +
          '<span class="egd-label">Last event</span><b class="egd-value">{{info.diag.lastEvent || "n/a"}}</b>' +
        '</div>' +
        '<div class="egd-foot" ng-if="info.diag.lastError"><span class="egd-error">Last error: {{info.diag.lastError}}</span></div>' +
      '</div></div>',
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope) {
      scope.info = null;
      scope.live = false;
      scope.value = function (v) { return v == null ? 'n/a' : v; };
      bngApi.engineLua('if extensions.e2r_world and extensions.e2r_world.setGrassDebugVisible then extensions.e2r_world.setGrassDebugVisible(true) end');
      scope.$on('EarthNGGrassDebugUpdate', function (event, payload) {
        scope.$evalAsync(function () {
          if (payload) {
            payload.diag = payload.diag || {};
            payload.groundCover = payload.groundCover || {};
          }
          scope.info = payload || null;
          scope.live = !!payload;
        });
      });
      scope.$on('$destroy', function () {
        bngApi.engineLua('if extensions.e2r_world and extensions.e2r_world.setGrassDebugVisible then extensions.e2r_world.setGrassDebugVisible(false) end');
      });
    }
  };
}]);
