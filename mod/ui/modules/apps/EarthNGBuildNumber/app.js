// Compact, independently hideable build-number HUD.
angular.module('beamng.apps')
.directive('earthngBuildNumber', [function () {
  return {
    template: '<div class="bngApp" style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;overflow:hidden;background:rgba(10,15,22,.88);border-radius:4px;color:#8fcaff;font:800 24px/1 Roboto,Arial,sans-serif;letter-spacing:.04em;white-space:nowrap;">BUILD {{build}}</div>',
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope) {
      scope.build = '--';
      scope.$on('EarthNGBuildNumberUpdate', function (event, payload) {
        if (!payload || payload.build == null) return;
        scope.$evalAsync(function () {
          scope.build = String(payload.build);
        });
      });
    }
  };
}]);
