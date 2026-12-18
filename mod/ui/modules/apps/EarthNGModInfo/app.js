angular.module('beamng.apps')
.directive('earthngModInfo', [function () {
  return {
    templateUrl: '/ui/modules/apps/EarthNGModInfo/app.html',
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope) {
      scope.info = {
        version: '0.2', build: 'Waiting for EarthNG…', status: 'Waiting for data…',
        changes: [], checks: [], fallbackActive: false, fallbackTiles: 0, move: null, unchanged: ''
      };
      scope.hasData = false;
      var update = function (event, data) {
        if (!data) return;
        scope.$evalAsync(function () {
          scope.info = data;
          scope.hasData = true;
        });
      };
      scope.$on('EarthNGModInfoUpdate', update);
    }
  };
}]);
