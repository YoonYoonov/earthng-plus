// EarthNG Taxi phone: the UI is a view; dispatch, navigation and money live in GE Lua.
angular.module('beamng.apps').directive('earthngTaxi', [function () {
  var CSS = [
    '.taxi{height:100%;width:100%;display:flex;flex-direction:column;background:rgba(10,15,24,.94);color:#f5f7fb;',
    'font:13px/1.35 "Overpass",sans-serif;border:1px solid rgba(255,255,255,.12);border-radius:12px;overflow:hidden;',
    'box-shadow:0 8px 28px rgba(0,0,0,.4);user-select:none}',
    '.taxi *{box-sizing:border-box}.taxi-head{padding:12px 14px;background:linear-gradient(120deg,#17263b,#101722);',
    'border-bottom:1px solid rgba(255,255,255,.1);display:flex;align-items:center;gap:10px}',
    '.taxi-logo{font-size:20px}.taxi-name{font-weight:800;font-size:15px;letter-spacing:.04em}',
    '.taxi-state{margin-left:auto;font-size:11px;color:#9daabd}.taxi-body{padding:12px;overflow:auto;flex:1}',
    '.taxi-balance{font-size:25px;font-weight:800;color:#8ce0b1}.taxi-muted{color:#9ba8ba;font-size:11px}',
    '.taxi-line{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:8px 0}',
    '.taxi-btn{border:0;border-radius:7px;padding:8px 11px;background:#2676d2;color:white;font:inherit;font-weight:700;cursor:pointer}',
    '.taxi-btn:disabled{opacity:.4;cursor:default}.taxi-btn.secondary{background:#344256}.taxi-btn.green{background:#188653}',
    '.taxi-order{background:#1b2635;border:1px solid rgba(255,255,255,.08);border-radius:8px;padding:10px;margin:8px 0}',
    '.taxi-order strong{display:block;font-size:13px}.taxi-order small{display:block;color:#aab7c8;margin:3px 0 8px}',
    '.taxi-price{color:#8ce0b1;font-weight:800}.taxi-section{font-size:10px;color:#8c9bb0;letter-spacing:.12em;text-transform:uppercase;margin:15px 0 6px}',
    '.taxi-foot{padding:9px 12px;border-top:1px solid rgba(255,255,255,.1);display:flex;gap:8px}',
    '.taxi-empty{padding:20px 8px;text-align:center;color:#aab7c8}'
  ].join('');
  function node(tag, cls, value) { var e=document.createElement(tag); if(cls)e.className=cls; if(value!==undefined)e.textContent=value; return e; }
  return {
    template:'<div class="bngApp taxi"><style>'+CSS+'</style><div class="taxi-head"><span class="taxi-logo">🚕</span><span class="taxi-name">EARTHNG TAXI</span><span class="taxi-state"></span></div><div class="taxi-body"></div><div class="taxi-foot"></div></div>',
    replace:true, restrict:'EA', scope:true,
    link:function(scope, element) {
      var root=element[0], body=root.querySelector('.taxi-body'), stateEl=root.querySelector('.taxi-state'), foot=root.querySelector('.taxi-foot');
      var data={online:false,phase:'offline',orders:[],balance:0,totalEarned:0,totalDistance:0,trips:0,averageRating:5,bestFare:0,active:null};
      function lua(code){bngApi.engineLua(code);}
      function button(label, cls, fn){var b=node('button','taxi-btn '+(cls||''),label);b.addEventListener('click',fn);return b;}
      function render(d){
        data=d||data; stateEl.textContent=data.online?'НА ЛИНИИ':'НЕ В СЕТИ'; body.innerHTML=''; foot.innerHTML='';
        var bal=node('div','taxi-muted','БАЛАНС'); body.appendChild(bal); body.appendChild(node('div','taxi-balance',Math.round(data.balance||0).toLocaleString('ru-RU')+' ₽'));
        var stats=node('div','taxi-line'); stats.appendChild(node('span','taxi-muted','Заказы: '+(data.trips||0))); stats.appendChild(node('span','taxi-muted','Рейтинг: '+Number(data.averageRating||5).toFixed(2)+' ★')); body.appendChild(stats);
        var earned=node('div','taxi-line'); earned.appendChild(node('span','taxi-muted','Всего заработано')); earned.appendChild(node('strong','',(data.totalEarned||0).toLocaleString('ru-RU')+' ₽')); body.appendChild(earned);
        var driven=node('div','taxi-line'); driven.appendChild(node('span','taxi-muted','Пробег с пассажирами')); driven.appendChild(node('strong','',((data.totalDistance||0)/1000).toFixed(1)+' км')); body.appendChild(driven);
        var record=node('div','taxi-line'); record.appendChild(node('span','taxi-muted','Рекордный чек')); record.appendChild(node('strong','',(data.bestFare||0).toLocaleString('ru-RU')+' ₽')); body.appendChild(record);
        body.appendChild(node('div','taxi-section',data.active?'ТЕКУЩИЙ ЗАКАЗ':'ДОСТУПНЫЕ ЗАКАЗЫ'));
        if(data.active){
          var a=data.active.order||{}, card=node('div','taxi-order');
          card.appendChild(node('strong', '', (data.active.phase==='pickup'?'Забрать клиента: ':'Куда везём: ')+(data.active.phase==='pickup'?(a.pickupLabel||'Точка посадки'):(a.label||'Назначение'))));
          card.appendChild(node('small','', 'Тариф '+(a.tier||'')+' · '+((a.distance||0)/1000).toFixed(1)+' км'));
          card.appendChild(node('div','taxi-price',(a.fare||0).toLocaleString('ru-RU')+' ₽')); body.appendChild(card);
          foot.appendChild(button('Отменить заказ','secondary',function(){lua('if e2r_world then e2r_world.taxiCancel() end');}));
        } else if(data.orders&&data.orders.length){
          data.orders.forEach(function(o){
            var card=node('div','taxi-order');
            card.appendChild(node('strong','',o.label||'Поездка'));
            card.appendChild(node('small','', 'Посадка: '+(o.pickupLabel||'рядом')+' · '+o.tier+' · '+(o.distance/1000).toFixed(1)+' км'));
            var line=node('div','taxi-line'); line.appendChild(node('span','taxi-price',o.fare.toLocaleString('ru-RU')+' ₽'));
            line.appendChild(button('Принять','',function(){lua('if e2r_world then e2r_world.taxiAccept('+Number(o.id)+') end');})); card.appendChild(line); body.appendChild(card);
          });
        } else body.appendChild(node('div','taxi-empty',data.online?'Ищем реальные точки поблизости. Заказы появятся после загрузки данных карты.':'Включи режим «На линии», чтобы получать заказы.'));
        var toggle=button(data.online?'Сойти с линии':'Выйти на линию',data.online?'secondary':'green',function(){lua('if e2r_world then e2r_world.taxiToggle('+(data.online?'false':'true')+') end');});
        foot.appendChild(toggle);
      }
      scope.$on('EarthNGTaxi',function(event,payload){scope.$evalAsync(function(){render(payload);});});
      lua('if e2r_world and e2r_world.taxiStatus then guihooks.trigger("EarthNGTaxi", e2r_world.taxiStatus()) end');
    }
  };
}]);
