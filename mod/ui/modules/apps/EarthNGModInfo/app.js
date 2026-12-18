// EarthNG MOD INFO. Use the same inline-template app architecture as the working EarthNG
// settings app. The scroll viewport and its draggable scrollbar are owned by this directive,
// not by a separately fetched template or the BeamNG app root.
angular.module('beamng.apps')
.directive('earthngModInfo', [function () {
  var CSS = [
    '.emi{width:100%;height:100%;min-width:0;min-height:0;display:flex;flex-direction:column;',
    'overflow:hidden;box-sizing:border-box;color:#e9edf2;background:rgba(13,18,25,.96);',
    'font:13px/1.45 Roboto,Arial,sans-serif;border-radius:4px}',
    '.emi *{box-sizing:border-box}',
    '.emi-head{display:flex;align-items:center;gap:8px;flex:0 0 auto;padding:10px 12px;',
    'background:linear-gradient(110deg,rgba(24,38,53,.98),rgba(14,20,29,.98));',
    'border-bottom:2px solid #ff7b32;box-shadow:0 2px 8px rgba(0,0,0,.25)}',
    '.emi-title{font-size:15px;font-weight:800;letter-spacing:.07em;color:#fff}',
    '.emi-build{margin-left:auto;color:#91caff;font:11px monospace;text-align:right}',
    '.emi-main{display:flex;flex:1 1 0;min-height:0;min-width:0;overflow:hidden}',
    '.emi-scroll{flex:1 1 auto;min-width:0;min-height:0;height:100%;overflow-x:hidden;overflow-y:scroll;',
    'padding:9px 10px 18px 12px;overscroll-behavior:contain;outline:none;touch-action:pan-y;',
    'scrollbar-width:none;-ms-overflow-style:none}',
    '.emi-scroll::-webkit-scrollbar{width:0;height:0;display:none}',
    '.emi-scroll:focus{outline:none}',
    '.emi-bar{position:relative;flex:0 0 14px;width:14px;margin:5px 4px 5px 0;',
    'background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.08);border-radius:8px;',
    'cursor:pointer;touch-action:none;user-select:none}',
    '.emi-thumb{position:absolute;left:1px;top:0;width:10px;min-height:28px;border-radius:7px;',
    'background:linear-gradient(180deg,#9fc8e8,#5f88aa);border:1px solid rgba(255,255,255,.38);',
    'box-shadow:0 1px 5px rgba(0,0,0,.45);cursor:grab}',
    '.emi-thumb:hover{background:linear-gradient(180deg,#c1e1fa,#79a8cf)}',
    '.emi-thumb.drag{cursor:grabbing;background:#d3eaff}',
    '.emi-status{margin:0 0 10px;padding:9px 10px;border-left:3px solid #e8ad58;',
    'background:rgba(232,173,88,.09);color:#f0d19a;border-radius:2px}',
    '.emi-section{display:block;padding-bottom:10px}',
    '.emi-section h3{margin:13px 0 6px;padding-bottom:4px;color:#8fc7ff;font-size:11px;',
    'font-weight:800;letter-spacing:.09em;text-transform:uppercase;border-bottom:1px solid rgba(143,199,255,.18)}',
    '.emi-section ul,.emi-section ol{margin:4px 0 10px;padding-left:21px}',
    '.emi-section li{margin:5px 0;color:#dce4ec}',
    '.emi-metrics{padding:9px 10px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);border-radius:4px}',
    '.emi-metrics div{padding:3px 0;border-bottom:1px solid rgba(255,255,255,.045)}',
    '.emi-metrics div:last-child{border-bottom:0}',
    '.emi-good{color:#8ce0a4}.emi-muted{color:#e5c27a}',
    '.emi-foot{margin-top:11px;color:#9eabb9;font-size:11px}',
    '.emi-empty{padding:12px;color:#e5c27a}',
    '.emi-bar.hidden{visibility:hidden}',
    '@media(max-width:360px){.emi-title{font-size:13px}.emi-build{font-size:9px}}'
  ].join('');

  var TEMPLATE = '<div class="bngApp emi">' +
    '<style>' + CSS + '</style>' +
    '<div class="emi-head"><span class="emi-title">EARTHNG MOD INFO</span><span class="emi-build">{{info.build}}</span></div>' +
    '<div class="emi-main">' +
      '<div class="emi-scroll" role="region" aria-label="Информация о модификации EarthNG" tabindex="0">' +
        '<div class="emi-status" ng-class="{\'emi-empty\': !hasData}">{{info.status}}</div>' +
        '<div class="emi-section" ng-if="hasData">' +
          '<h3>Изменения сборки</h3><ul><li ng-repeat="line in info.changes track by $index">{{line}}</li></ul>' +
          '<h3>Что протестировать</h3><ol><li ng-repeat="line in info.checks track by $index">{{line}}</li></ol>' +
          '<h3>Диагностика травы</h3>' +
          '<div class="emi-metrics">' +
            '<div class="emi-section">Штатный GroundCover (последний кадр)</div>' +
            '<div>Отрисовано ячеек: <b>{{info.groundCover.cells == null ? \'н/д\' : info.groundCover.cells}}</b></div>' +
            '<div>Билбордов: <b>{{info.groundCover.billboards == null ? \'н/д\' : (info.groundCover.billboards | number:0)}}</b></div>' +
            '<div>Пакетов отрисовки: {{info.groundCover.batches == null ? \'н/д\' : info.groundCover.batches}}</div>' +
            '<div>Инстансных форм: {{info.groundCover.shapes == null ? \'н/д\' : info.groundCover.shapes}}</div>' +
            '<div ng-if="info.move">Перенос блока: {{moveKind(info.move.kind)}} / {{movePhase(info.move.phase)}}, участков {{info.move.completedChunks}} из {{info.move.chunks}}</div>' +
            '<div ng-if="!info.move">Перенос TerrainBlock ещё не записан.</div>' +
          '</div>' +
          '<h3>Диагностика работы GroundCover</h3>' +
          '<div class="emi-metrics" ng-if="info.diag">' +
            '<div>Вызовы шага травы: <b>{{info.diag.stepCalls}}</b>, активных кадров: <b>{{info.diag.activeFrames}}</b></div>' +
            '<div>Кадров в движении: <b>{{info.diag.movingFrames}}</b>, переносов требуется: <b>{{info.diag.moveDue}}</b>, блоков записано: <b>{{info.diag.movesCommitted}}</b></div>' +
            '<div>Сборы начаты: <b>{{info.diag.gatherStarts}}</b>, завершены: <b>{{info.diag.gatherFinishes}}</b>, последний сбор: {{info.diag.lastGatherSeconds | number:1}} с; сбор для переноса: {{info.diag.gatherIsMove ? "да" : "нет"}}</div>' +
            '<div>Последний запрос переноса: {{info.diag.lastMoveDueAt | number:1}} с, цель: <b>{{info.diag.lastMoveTarget}}</b>; последний сбор начат/завершён: {{info.diag.lastGatherStartedAt | number:1}} / {{info.diag.lastGatherFinishedAt | number:1}} с</div>' +
            '<div>Кадров в движении: <b>{{info.diag.movingFrames}}</b>, текущая скорость: <b>{{info.diag.speedKmh | number:1}} км/ч</b></div>' +
            '<div>TerrainBlock: <b>{{info.diag.blockPresent ? "есть" : "нет"}}</b> ({{info.diag.blockX}}, {{info.diag.blockY}})</div>' +
            '<div>Сбор данных: <b>{{info.diag.workActive ? "идёт" : "нет"}}</b>; очередь чанков: <b>{{info.diag.patchActive ? "есть" : "нет"}}</b></div>' +
            '<div>Чанков в очереди: <b>{{info.diag.patchTotal}}</b>, осталось: <b>{{info.diag.patchRemaining}}</b>, обработано всего: <b>{{info.diag.patchChunksDone}}</b></div>' +
            '<div>Вызовов updateGrid: <b>{{info.diag.updateGridCalls}}</b>; postApply: <b>{{info.diag.postApplyCalls}}</b>; чанков запрошено после переноса: <b>{{info.diag.refreshQueued}}</b></div>' +
            '<div>GroundCover объектов: <b>{{info.diag.covers}}</b>; ожидают создания: <b>{{info.diag.coversLeft}}</b>; stale: <b>{{info.diag.stale ? "да" : "нет"}}</b>; still: <b>{{info.diag.still ? "да" : "нет"}}</b></div>' +
            '<div>Последнее событие: <b>{{info.diag.lastEvent}}</b> в {{info.diag.lastEventAt | number:1}} с; последний updateGrid: {{info.diag.lastUpdateGridAt | number:1}} с; последний postApply: {{info.diag.lastPostApplyAt | number:1}} с</div>' +
            '<div>Последний обновлённый участок: <b>{{info.diag.lastGridRect}}</b></div>' +
            '<div ng-if="info.diag.lastError">Ошибка turf: <b>{{info.diag.lastError}}</b></div>' +
          '</div>' +
          '<div class="emi-empty" ng-if="!info.diag">Диагностические данные пока недоступны.</div>' +
          '<p class="emi-foot">{{info.unchanged}}</p>' +
        '</div>' +
        '<div ng-if="!hasData" class="emi-empty">Ожидание данных от EarthNG. Убедитесь, что уровень EarthNG загружен.</div>' +
      '</div>' +
      '<div class="emi-bar" role="scrollbar" aria-controls="emi-scroll" aria-label="Прокрутка содержимого" aria-orientation="vertical" tabindex="0">' +
        '<div class="emi-thumb"></div>' +
      '</div>' +
    '</div>' +
  '</div>';

  return {
    template: TEMPLATE,
    replace: true,
    restrict: 'EA',
    scope: true,
    link: function (scope, element) {
      scope.info = {
        version: '0.2', build: 'Ожидание EarthNG…', status: 'Ожидание данных…',
        changes: [], checks: [], groundCover: {cells: null, billboards: null, batches: null, shapes: null}, move: null, unchanged: ''
      };
      scope.hasData = false;
      scope.moveKind = function (value) {
        return {'terrain-reload': 'перезагрузка TerrainBlock'}[value] || value || 'неизвестно';
      };
      scope.movePhase = function (value) {
        return {starting: 'начало', 'postApply-done': 'перестроение TerrainBlock завершено'}[value] || value || 'неизвестно';
      };

      var root = element[0];
      var viewport = root.querySelector('.emi-scroll');
      var bar = root.querySelector('.emi-bar');
      var thumb = root.querySelector('.emi-thumb');
      var drag = null;
      var destroyed = false;

      function updateThumb() {
        if (destroyed) return;
        var view = viewport.clientHeight;
        var full = viewport.scrollHeight;
        var track = bar.clientHeight;
        var maxScroll = Math.max(0, full - view);
        var thumbH = full > 0 ? Math.max(28, Math.min(track, track * view / full)) : track;
        var maxTop = Math.max(0, track - thumbH);
        var top = maxScroll > 0 ? maxTop * viewport.scrollTop / maxScroll : 0;
        thumb.style.height = thumbH + 'px';
        thumb.style.transform = 'translateY(' + top + 'px)';
        bar.classList.toggle('hidden', maxScroll <= 1);
        bar.setAttribute('aria-valuemin', '0');
        bar.setAttribute('aria-valuemax', String(Math.round(maxScroll)));
        bar.setAttribute('aria-valuenow', String(Math.round(viewport.scrollTop)));
      }

      function scrollFromPointer(clientY) {
        if (!drag) return;
        var rect = bar.getBoundingClientRect();
        var track = bar.clientHeight;
        var thumbH = thumb.offsetHeight;
        var maxTop = Math.max(0, track - thumbH);
        var top = Math.max(0, Math.min(maxTop, clientY - rect.top - drag.grab));
        var maxScroll = Math.max(0, viewport.scrollHeight - viewport.clientHeight);
        viewport.scrollTop = maxTop > 0 ? top / maxTop * maxScroll : 0;
        updateThumb();
      }

      function onMove(e) { if (drag) { e.preventDefault(); scrollFromPointer(e.clientY); } }
      function onUp() {
        if (!drag) return;
        drag = null;
        thumb.classList.remove('drag');
        document.removeEventListener('mousemove', onMove, true);
        document.removeEventListener('mouseup', onUp, true);
      }
      function onBarDown(e) {
        if (e.button !== 0) return;
        e.preventDefault();
        e.stopPropagation();
        var rect = thumb.getBoundingClientRect();
        if (e.target === thumb || thumb.contains(e.target)) {
          drag = {grab: e.clientY - rect.top};
        } else {
          var direction = e.clientY < rect.top ? -1 : 1;
          viewport.scrollTop += direction * viewport.clientHeight * 0.85;
          updateThumb();
          return;
        }
        thumb.classList.add('drag');
        document.addEventListener('mousemove', onMove, true);
        document.addEventListener('mouseup', onUp, true);
      }
      function onWheel(e) {
        if (!e) return;
        e.preventDefault();
        e.stopPropagation();
        viewport.scrollTop += e.deltaY || e.wheelDelta * -1 || 0;
        updateThumb();
      }
      function onKey(e) {
        var amount = Math.max(40, viewport.clientHeight * 0.8);
        if (e.key === 'ArrowDown') viewport.scrollTop += 40;
        else if (e.key === 'ArrowUp') viewport.scrollTop -= 40;
        else if (e.key === 'PageDown') viewport.scrollTop += amount;
        else if (e.key === 'PageUp') viewport.scrollTop -= amount;
        else if (e.key === 'Home') viewport.scrollTop = 0;
        else if (e.key === 'End') viewport.scrollTop = viewport.scrollHeight;
        else return;
        e.preventDefault();
        updateThumb();
      }

      viewport.addEventListener('scroll', updateThumb);
      viewport.addEventListener('wheel', onWheel, {passive: false});
      viewport.addEventListener('keydown', onKey);
      bar.addEventListener('mousedown', onBarDown);
      window.addEventListener('resize', updateThumb);

      var update = function (event, data) {
        if (!data) return;
        scope.$evalAsync(function () {
          scope.info = data;
          scope.hasData = true;
          setTimeout(updateThumb, 0);
        });
      };
      scope.$on('EarthNGModInfoUpdate', update);
      scope.$on('$destroy', function () {
        destroyed = true;
        onUp();
        viewport.removeEventListener('scroll', updateThumb);
        viewport.removeEventListener('wheel', onWheel);
        viewport.removeEventListener('keydown', onKey);
        bar.removeEventListener('mousedown', onBarDown);
        window.removeEventListener('resize', updateThumb);
      });
      setTimeout(updateThumb, 0);
    }
  };
}]);
