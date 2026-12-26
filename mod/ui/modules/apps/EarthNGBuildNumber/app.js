// Static NextGen build label. Increment this integer once per terrain/runtime build.
angular.module('beamng.apps')
.directive('earthngBuildNumber', [function () {
  return {
    template: '<div class="bngApp" style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;overflow:hidden;background:rgba(10,15,22,.88);border-radius:4px;color:#8fcaff;font:800 24px/1 Roboto,Arial,sans-serif;letter-spacing:.04em;white-space:nowrap;">NEXTGEN BUILD 1</div>',
    replace: true,
    restrict: 'EA'
  };
}]);
