// EarthNG Taxi phone. The GE Lua extension owns dispatch, navigation and persistent money.
angular.module('beamng.apps').directive('earthngTaxi', [function () {
  var CSS = [
    '.taxi{position:relative;height:100%;width:100%;font:13px/1.35 "Overpass",sans-serif;color:#f5f7fb;user-select:none}',
    '.taxi-phone{height:100%;width:100%;display:flex;flex-direction:column;background:rgba(10,15,24,.96);',
    'border:1px solid rgba(255,255,255,.14);border-radius:14px;overflow:hidden;box-shadow:0 10px 34px rgba(0,0,0,.48)}',
    '.taxi-head{padding:11px 12px;background:linear-gradient(120deg,#1b3450,#101722);border-bottom:1px solid rgba(255,255,255,.1);',
    'display:flex;align-items:center;gap:9px;cursor:move;touch-action:none}',
    '.taxi-logo{font-size:21px}.taxi-name{font-weight:800;font-size:14px;letter-spacing:.06em}.taxi-state{margin-left:auto;font-size:10px;color:#aab8ca}',
    '.taxi-tools{display:flex;gap:4px}.taxi-tool{width:24px;height:24px;border:0;border-radius:6px;background:rgba(255,255,255,.12);color:#fff;cursor:pointer;font-size:15px}',
    '.taxi-body{padding:12px;overflow:auto;flex:1}.taxi-balance{font-size:25px;font-weight:800;color:#8ce0b1}',
    '.taxi-muted{color:#9ba8ba;font-size:11px}.taxi-line{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:8px 0}',
    '.taxi-btn{border:0;border-radius:7px;padding:8px 11px;background:#2676d2;color:white;font:inherit;font-weight:700;cursor:pointer}',
    '.taxi-btn:disabled{opacity:.4;cursor:default}.taxi-btn.secondary{background:#344256}.taxi-btn.green{background:#188653}',
    '.taxi-order{background:#1b2635;border:1px solid rgba(255,255,255,.08);border-radius:8px;padding:10px;margin:8px 0}',
    '.taxi-order strong{display:block;font-size:13px}.taxi-order small{display:block;color:#aab7c8;margin:3px 0 8px}',
    '.taxi-price{color:#8ce0b1;font-weight:800}.taxi-section{font-size:10px;color:#8c9bb0;letter-spacing:.12em;margin:15px 0 6px}',
    '.taxi-foot{padding:9px 12px;border-top:1px solid rgba(255,255,255,.1);display:flex;gap:8px}',
    '.taxi-empty{padding:20px 8px;text-align:center;color:#aab7c8}.taxi-launch{height:54px;width:54px;border-radius:16px;',
    'border:1px solid rgba(255,255,255,.2);background:rgba(12,20,32,.96);color:white;box-shadow:0 8px 26px rgba(0,0,0,.45);',
    'font-size:25px;cursor:pointer;position:relative}.taxi-dot{position:absolute;right:-3px;top:-3px;width:13px;height:13px;border-radius:50%;',
    'background:#ff4d5e;border:2px solid #101722}.taxi-compact{display:flex;align-items:flex-start;justify-content:flex-end;height:100%;width:100%}',
    '.taxi-hidden{display:none!important}.taxi-dragging{opacity:.92}',
    '.taxi-nav{display:flex;gap:6px;padding:8px 10px;background:#111b29;border-bottom:1px solid rgba(255,255,255,.08)}',
    '.taxi-nav button{flex:1;padding:7px 4px;border:0;border-radius:7px;background:#26364b;color:#b9c8da;font:inherit;font-weight:700;cursor:pointer}',
    '.taxi-nav button.active{background:#2676d2;color:white}',
    '.bank-card{padding:15px;border-radius:12px;background:linear-gradient(135deg,#126c55,#153e55);margin:8px 0 12px}',
    '.bank-card small{display:block;color:#c5e8dc}.bank-card strong{display:block;font-size:25px;margin:6px 0}',
    '.bank-actions{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:8px 0}',
    '.bank-row{display:flex;justify-content:space-between;align-items:center;padding:9px 2px;border-bottom:1px solid rgba(255,255,255,.08);gap:8px}',
    '.bank-row small{display:block;color:#9ba8ba}.bank-input{width:100%;box-sizing:border-box;padding:8px;border-radius:7px;border:1px solid #40516a;background:#101a28;color:#fff;margin:5px 0}',
    '.bank-positive{color:#8ce0b1}.bank-negative{color:#ff9b9b}'
  ].join('');
  function node(tag, cls, value) { var e=document.createElement(tag); if(cls)e.className=cls; if(value!==undefined)e.textContent=value; return e; }
  return {
    template:'<div class="bngApp taxi"><style>'+CSS+'</style><div class="taxi-compact"><button class="taxi-launch" title="EarthNG Taxi">🚕<i class="taxi-dot taxi-hidden"></i></button></div><div class="taxi-phone taxi-hidden"><div class="taxi-head"><span class="taxi-logo">🚕</span><span class="taxi-name">EARTHNG TAXI</span><span class="taxi-state"></span><span class="taxi-tools"><button class="taxi-tool taxi-min" title="Свернуть">−</button><button class="taxi-tool taxi-close" title="Закрыть">×</button></span></div><div class="taxi-nav"><button class="active" data-view="home">⌂ Домой</button><button data-view="taxi">🚕 Такси</button><button data-view="reviews">★ Отзывы</button><button data-view="bank">🏦 Банк</button><button data-view="auto">⛽ АЗС</button></div><div class="taxi-body"></div><div class="taxi-foot"></div></div></div>',
    replace:true, restrict:'EA', scope:true,
    link:function(scope, element) {
      var root=element[0], phone=root.querySelector('.taxi-phone'), compact=root.querySelector('.taxi-compact');
      var launcher=root.querySelector('.taxi-launch'), dot=root.querySelector('.taxi-dot');
      var body=root.querySelector('.taxi-body'), stateEl=root.querySelector('.taxi-state'), foot=root.querySelector('.taxi-foot');
      var data={online:false,phase:'offline',orders:[],balance:0,totalEarned:0,totalDistance:0,trips:0,averageRating:5,bestFare:0,active:null};
      var opened=false, drag=null, view='home';
      function lua(code){bngApi.engineLua(code);}
      function button(label, cls, fn){var b=node('button','taxi-btn '+(cls||''),label);b.addEventListener('click',fn);return b;}
      function setOpen(value){
        opened=!!value;
        phone.classList.toggle('taxi-hidden',!opened);
        compact.classList.toggle('taxi-hidden',opened);
        root.style.width=opened?'340px':'54px';
        root.style.height=opened?'520px':'54px';
      }
      function finance(action,value){
        var arg=typeof value==='number'?String(Math.floor(value)):('\''+String(value||'').replace(/\\/g,'\\\\').replace(/'/g,"\\'")+'\'');
        lua('if e2r_world and e2r_world.taxiFinance then e2r_world.taxiFinance(\''+action+'\','+arg+') end');
      }
      function renderHome(){
        body.appendChild(node('div','taxi-muted','EARTHNG PHONE · ГЛАВНЫЙ ЭКРАН'));
        var card=node('div','bank-card');card.appendChild(node('small','','Доступно на карте'));card.appendChild(node('strong','',Number(data.balance||0).toLocaleString('ru-RU')+' ₽'));card.appendChild(node('small','',data.online?'Такси на линии':'Такси не в сети'));body.appendChild(card);
        var apps=node('div','bank-actions');
        [['🚕','Такси','taxi'],['★','Отзывы','reviews'],['🏦','Банк','bank'],['⛽','АЗС','auto']].forEach(function(x){var b=button(x[0]+'\n'+x[1],'secondary',function(){view=x[2];render(data);});b.style.minHeight='76px';b.style.whiteSpace='pre-line';b.style.fontSize='15px';apps.appendChild(b);});
        body.appendChild(apps);
        body.appendChild(node('div','taxi-muted','Другие сервисы появятся на главном экране после подключения реальных игровых механик. Нерабочих иконок здесь не будет.'));
        foot.appendChild(button('Открыть такси','green',function(){view='taxi';render(data);}));
      }
      function renderAuto(){
        body.appendChild(node('div','taxi-muted','АЗС · ОПЛАТА С КАРТЫ'));
        var card=node('div','bank-card');card.appendChild(node('small','','Доступно на карте'));card.appendChild(node('strong','',Number(data.balance||0).toLocaleString('ru-RU')+' ₽'));card.appendChild(node('small','','Заправка доступна только рядом с реальной АЗС EarthNG. Списывается стоимость недостающего топлива.'));body.appendChild(card);
        body.appendChild(node('div','taxi-section','ВЫБРАТЬ ТАРИФ ТОПЛИВА'));
        [['ai92','АИ-92 · 58 ₽/л'],['ai95','АИ-95 · 62 ₽/л'],['ai100','АИ-100 · 70 ₽/л'],['diesel','ДТ · 64 ₽/л']].forEach(function(x){body.appendChild(button(x[1],'',function(){lua('if e2r_world and e2r_world.taxiRefuel then e2r_world.taxiRefuel(\''+x[0]+'\') end');}));});
        body.appendChild(node('div','taxi-muted','Для бензиновых баков выбирается тариф АИ, для дизельных баков ДТ. В BeamNG тип gasoline не моделирует октановое число отдельно, поэтому разница АИ-92/95/100 пока только в цене, а не в характеристиках двигателя.'));
        foot.appendChild(button('На главный экран','secondary',function(){view='home';render(data);}));
      }
      function renderReviews(){
        body.appendChild(node('div','taxi-muted','ПОСЛЕДНИЕ ОТЗЫВЫ · EARTHNG TAXI'));
        var reviews=data.reviews||[];
        if(!reviews.length){body.appendChild(node('div','taxi-empty','Отзывов пока нет. Сначала придётся кого-нибудь довезти.'));}
        reviews.slice(0,20).forEach(function(r){
          var card=node('div','taxi-order');
          card.appendChild(node('strong','',(Number(r.rating||0).toFixed(1)+' ★')));
          card.appendChild(node('small','',(r.pickup||'Адрес подачи не указан')+' → '+(r.destination||'Адрес назначения не указан')));
          var violations=r.violations||[];
          card.appendChild(node('small',violations.length?'bank-negative':'bank-positive',violations.length?'Нарушения: '+violations.join(', '):'Нарушений не зафиксировано'));
          card.appendChild(node('div','',r.review||'Клиент не оставил текстовый отзыв.'));
          body.appendChild(card);
        });
        foot.appendChild(button('На главный экран','secondary',function(){view='home';render(data);}));
      }
      function renderBank(){
        var f=data.finance||{}, money=Number(data.balance||0), savings=Number(f.savings||0);
        body.appendChild(node('div','taxi-muted','СЧЁТ · EARTHNG BANK'));
        var card=node('div','bank-card'); card.appendChild(node('small','','Основная карта · RUB')); card.appendChild(node('strong','',money.toLocaleString('ru-RU')+' ₽')); card.appendChild(node('small','','Накопительный счёт: '+savings.toLocaleString('ru-RU')+' ₽ · '+(Number(f.interestRate||.004)*100).toFixed(2)+'% за игровой час')); body.appendChild(card);
        var amount=node('input','bank-input'); amount.type='number'; amount.min='1'; amount.step='100'; amount.placeholder='Сумма перевода, ₽'; body.appendChild(amount);
        var actions=node('div','bank-actions');
        actions.appendChild(button('На накопительный','',function(){finance('deposit',Number(amount.value));}));
        actions.appendChild(button('С накопительного','secondary',function(){finance('withdraw',Number(amount.value));})); body.appendChild(actions);
        body.appendChild(node('div','taxi-section','КРЕДИТЫ'));
        body.appendChild(node('div','bank-row','Задолженность: '+Number(f.loan||0).toLocaleString('ru-RU')+' ₽'));
        var loans=node('div','bank-actions'); loans.appendChild(button('Получить 15 000 ₽','',function(){finance('loan15');})); loans.appendChild(button('Получить 50 000 ₽','',function(){finance('loan50');})); body.appendChild(loans);
        body.appendChild(node('div','taxi-muted','Погашение автоматически удерживается из оплаты каждого заказа: '+Math.round(Number(f.loanRate||.1)*100)+'%.'));
        body.appendChild(node('div','taxi-section','НАЛОГИ И СТРАХОВКА'));
        var tax=node('div','bank-row'); tax.appendChild(node('span','','Налоговый режим')); tax.appendChild(node('strong','',f.taxMode==='company'?'6%':'4%')); body.appendChild(tax);
        var taxBtns=node('div','bank-actions'); taxBtns.appendChild(button('Самозанятый · 4%','',function(){finance('taxSelf');})); taxBtns.appendChild(button('Компания · 6%','secondary',function(){finance('taxCompany');})); body.appendChild(taxBtns);
        body.appendChild(node('div','bank-row','ОСАГО: '+(f.insurance?'оформлено · осталось '+Math.max(0,Number(f.insuranceUntilHour||0)-Number(f.gameHours||0))+' игровых ч.':'нет полиса')));
        if(!f.insurance) body.appendChild(button('Оформить ОСАГО · 6 000 ₽','',function(){finance('insurance');}));
        body.appendChild(node('div','taxi-section','КАРЬЕРНЫЕ ЛИЦЕНЗИИ'));
        var licenses=[['comfort','Комфорт','15 000'],['comfortPlus','Комфорт+','35 000'],['business','Бизнес','80 000'],['vip','Межгород VIP','120 000']];
        licenses.forEach(function(x){var row=node('div','bank-row');row.appendChild(node('span','',x[1]+' · '+x[2]+' ₽'));row.appendChild(button(f.licenses&&f.licenses[x[0]]?'Куплено':'Купить','',function(){finance('license',x[0]);}));body.appendChild(row);});
        body.appendChild(node('div','taxi-muted','Заказы без комиссии осталось: '+Math.max(0,Number(f.plusOrders||0))+' · смена действует до '+(Number(f.commissionUntil||0)>Date.now()/1000?new Date(Number(f.commissionUntil)*1000).toLocaleString('ru-RU'):'не активна')));
        body.appendChild(node('div','taxi-section','СМЕНА БЕЗ КОМИССИИ · 15%'));
        [['commission1h','1 час · 2 500 ₽'],['commission3h','3 часа · 6 000 ₽'],['commissionDay','День · 15 000 ₽'],['taxiPlus','Такси Плюс · 10 заказов · 5 000 ₽']].forEach(function(x){body.appendChild(button(x[1],'secondary',function(){finance(x[0]);}));});
        body.appendChild(node('div','taxi-section','ИСТОРИЯ ОПЕРАЦИЙ'));
        (f.transactions||[]).slice(0,30).forEach(function(t){var row=node('div','bank-row');var left=node('span','',t.label||t.kind||'Операция');row.appendChild(left);row.appendChild(node('strong',Number(t.amount||0)>=0?'bank-positive':'bank-negative',(Number(t.amount||0)>0?'+':'')+Number(t.amount||0).toLocaleString('ru-RU')+' ₽'));body.appendChild(row);});
        if(!(f.transactions||[]).length) body.appendChild(node('div','taxi-empty','Операций пока нет. Даже деньги пока не успели испортить настроение.'));
        foot.appendChild(button('На главный экран','secondary',function(){view='home';render(data);}));
      }
      function render(d){
        data=d||data; stateEl.textContent=data.online?'НА ЛИНИИ':'НЕ В СЕТИ';
        dot.classList.toggle('taxi-hidden',!(data.orders&&data.orders.length) && data.event!=='paid');
        body.innerHTML=''; foot.innerHTML='';
        root.querySelectorAll('.taxi-nav button').forEach(function(b){b.classList.toggle('active',b.dataset.view===view);});
        if(view==='home'){
          renderHome(); return;
        }
        if(view==='reviews'){
          renderReviews(); return;
        }
        if(view==='bank'){
          renderBank(); return;
        }
        if(view==='auto'){
          renderAuto(); return;
        }
        body.appendChild(node('div','taxi-muted','БАЛАНС'));
        body.appendChild(node('div','taxi-balance',Math.round(data.balance||0).toLocaleString('ru-RU')+' ₽'));
        if(!data.online && !data.active){
          var waitRow=node('label','bank-row');
          var waitLabel=node('span','','Ожидание клиента');
          var waitToggle=node('input',''); waitToggle.type='checkbox'; waitToggle.checked=data.waitEnabled===true;
          waitToggle.addEventListener('change',function(){lua('if e2r_world then e2r_world.taxiSetWaitEnabled('+(waitToggle.checked?'true':'false')+') end');});
          waitRow.appendChild(waitLabel); waitRow.appendChild(waitToggle); body.appendChild(waitRow);
          body.appendChild(node('div','taxi-muted','Посадка займёт случайное время до 2 минут. Первые 10 секунд бесплатны, затем +25 ₽ за каждые полные 10 секунд ожидания (максимум 300 ₽).'));
        }
        var stats=node('div','taxi-line'); stats.appendChild(node('span','taxi-muted','Выполнено: '+(data.trips||0)));
        stats.appendChild(node('span','taxi-muted','Рейтинг: '+Number(data.averageRating||5).toFixed(2)+' ★')); body.appendChild(stats);
        if(Number(data.demand||1)>1.01) body.appendChild(node('div','taxi-muted','Повышенный спрос · коэффициент ×'+Number(data.demand).toFixed(2)));
        var earned=node('div','taxi-line'); earned.appendChild(node('span','taxi-muted','Всего заработано')); earned.appendChild(node('strong','',(data.totalEarned||0).toLocaleString('ru-RU')+' ₽')); body.appendChild(earned);
        var driven=node('div','taxi-line'); driven.appendChild(node('span','taxi-muted','Пробег с пассажирами')); driven.appendChild(node('strong','',((data.totalDistance||0)/1000).toFixed(1)+' км')); body.appendChild(driven);
        var record=node('div','taxi-line'); record.appendChild(node('span','taxi-muted','Рекордный чек')); record.appendChild(node('strong','',(data.bestFare||0).toLocaleString('ru-RU')+' ₽')); body.appendChild(record);
        if(data.lastTrip){
          var last=node('div','taxi-order');
          last.appendChild(node('strong','','Последняя поездка · '+Number(data.lastTrip.rating||5).toFixed(1)+' ★'));
          last.appendChild(node('small','',(data.lastTrip.pickup||'Посадка')+' → '+(data.lastTrip.destination||'Назначение')));
          last.appendChild(node('div','taxi-price','Начислено до удержаний '+Number(data.lastTrip.grossFare||data.lastTrip.fare||0).toLocaleString('ru-RU')+' ₽'));
          last.appendChild(node('small','','На карту '+Number(data.lastTrip.netFare||data.lastTrip.fare||0).toLocaleString('ru-RU')+' ₽ · налог '+Number(data.lastTrip.tax||0).toLocaleString('ru-RU')+' ₽ · комиссия '+Number(data.lastTrip.commission||0).toLocaleString('ru-RU')+' ₽ · кредит '+Number(data.lastTrip.repayment||0).toLocaleString('ru-RU')+' ₽ · чаевые '+Number(data.lastTrip.tip||0).toLocaleString('ru-RU')+' ₽'));
          if(Number(data.lastTrip.waitingFee||0)>0) last.appendChild(node('small','','Ожидание клиента: '+Number(data.lastTrip.waitingSeconds||0)+' сек · доплата '+Number(data.lastTrip.waitingFee||0).toLocaleString('ru-RU')+' ₽'));
          last.appendChild(node('small','',data.lastTrip.review||''));
          body.appendChild(last);
        }
        body.appendChild(node('div','taxi-section',data.active?'ТЕКУЩАЯ ПОЕЗДКА':'ЗАКАЗЫ РЯДОМ'));
        if(data.active){
          var a=data.active.order||{}, card=node('div','taxi-order');
          card.appendChild(node('strong','','Откуда: '+(a.pickupLabel||'Адрес подачи не указан')));
          card.appendChild(node('small','','Куда: '+(a.label||'Адрес назначения не указан')));
          card.appendChild(node('small','', 'Тариф '+(a.tier||'')+' · '+((a.distance||0)/1000).toFixed(1)+' км'));
          card.appendChild(node('div','taxi-price',(a.fare||0).toLocaleString('ru-RU')+' ₽')); body.appendChild(card);
          if(data.active.phase==='ride') body.appendChild(node('div','taxi-muted','С пассажиром: '+((data.active.distance||0)/1000).toFixed(2)+' км'));
          if(data.active.phase==='pickup' && data.waitEnabled) body.appendChild(node('div','taxi-muted','Клиент идёт к машине: '+Math.round((data.active.boardingProgress||0)*100)+'%'));
          if(data.active.pickupFallback) body.appendChild(node('div','taxi-muted','Маршрутная сеть недоступна. Следуй к синему ориентиру на радаре и остановись у точки подачи. Заказ остаётся активным.'));
          body.appendChild(node('div','taxi-muted',data.active.phase==='pickup'?'Следуй к точке. После остановки клиент сядет автоматически.':'Вези пассажира к точке назначения. Остановись у неё для завершения.'));
          foot.appendChild(button('Отменить заказ','secondary',function(){lua('if e2r_world then e2r_world.taxiCancel() end');}));
        } else if(data.orders&&data.orders.length){
          data.orders.forEach(function(o){
            var card=node('div','taxi-order'); card.appendChild(node('strong','','Куда: '+(o.label||'Адрес назначения не указан')));
            card.appendChild(node('small','', 'Откуда: '+(o.pickupLabel||'Адрес подачи не указан')+' · до клиента '+(o.pickupGap||0)+' м · '+o.tier+' · '+(o.distance/1000).toFixed(1)+' км'));
            var line=node('div','taxi-line'); line.appendChild(node('span','taxi-price',o.fare.toLocaleString('ru-RU')+' ₽'));
            line.appendChild(button('Принять','',function(){lua('if e2r_world then e2r_world.taxiAccept('+Number(o.id)+') end');})); card.appendChild(line); body.appendChild(card);
          });
        } else body.appendChild(node('div','taxi-empty',data.online?'Ищем доступные точки на загруженных картах EarthNG.':'Выйди на линию, чтобы получать заказы.'));
        foot.appendChild(button(data.online?'Сойти с линии':'Выйти на линию',data.online?'secondary':'green',function(){
          lua('if e2r_world then e2r_world.taxiToggle('+(data.online?'false':'true')+') end');
        }));
      }
      root.querySelectorAll('.taxi-nav button').forEach(function(b){b.addEventListener('click',function(){view=b.dataset.view;render(data);});});
      launcher.addEventListener('click',function(){setOpen(true);});
      root.querySelector('.taxi-min').addEventListener('click',function(){setOpen(false);});
      root.querySelector('.taxi-close').addEventListener('click',function(){setOpen(false);});
      // Drag the phone by its title bar. Pointer capture keeps the drag smooth outside the header.
      var head=root.querySelector('.taxi-head');
      head.addEventListener('pointerdown',function(e){
        if(e.target.closest('button'))return;
        var r=root.getBoundingClientRect(); drag={x:e.clientX-r.left,y:e.clientY-r.top};
        root.style.width=r.width+'px'; root.style.height=r.height+'px';
        head.setPointerCapture(e.pointerId); root.classList.add('taxi-dragging');
      });
      head.addEventListener('pointermove',function(e){
        if(!drag)return;
        root.style.position='fixed'; root.style.left=(e.clientX-drag.x)+'px'; root.style.top=(e.clientY-drag.y)+'px';
        root.style.right='auto'; root.style.bottom='auto';
      });
      function endDrag(){drag=null;root.classList.remove('taxi-dragging');}
      head.addEventListener('pointerup',endDrag); head.addEventListener('pointercancel',endDrag);
      scope.$on('EarthNGTaxi',function(event,payload){scope.$evalAsync(function(){render(payload);});});
      scope.$on('EarthNGTaxiPhoneToggle',function(){scope.$evalAsync(function(){setOpen(!opened);});});
      setOpen(false);
      lua('if e2r_world and e2r_world.taxiStatus then guihooks.trigger("EarthNGTaxi", e2r_world.taxiStatus()) end');
    }
  };
}]);
