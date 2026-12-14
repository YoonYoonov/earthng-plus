"""Taxi dispatch/economy state machine against the game's Lua module."""
import unittest
from pathlib import Path

from lupa.luajit21 import LuaRuntime

SRC = Path(__file__).resolve().parents[1] / 'mod/lua/ge/extensions/e2r/taxi.lua'
WORLD = SRC.with_name('world.lua')


class TaxiTests(unittest.TestCase):
    def test_world_lua_parses_without_executing_game_hooks(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        loaded = lua.eval("function(source) return loadstring(source) end")(WORLD.read_text(encoding='utf8'))
        if isinstance(loaded, tuple):
            chunk, error = loaded
        else:
            chunk, error = loaded, None
        self.assertIsNotNone(chunk, error)

    def lua(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("""
          saved = nil
          jsonWriteFile = function(path, data) saved = {path=path, data=data}; return true end
          jsonReadFile = function() return nil end
          guihooks = {events={}}
          function guihooks.trigger(name, data)
            guihooks.events[#guihooks.events + 1] = {name=name, data=data}
          end
          taxi = nil
          function makeCar(x, y, speed)
            local p = {x=x, y=y}
            local v = {x=speed or 0, y=0}
            function v:length() return math.sqrt(self.x*self.x + self.y*self.y) end
            return function() return p, v end, p, v
          end
          navigator = {state='none', route=nil}
          function navigator.setDestination(x,y,lat,lon,car,lang)
            navigator.destination={x=x,y=y,lat=lat,lon=lon}
            navigator.route={points={car.x,car.y,x,y}}
            navigator.state='route'
          end
          function navigator.clear() navigator.state='none'; navigator.route=nil end
          function navigator.info() return navigator.state, navigator.route end
          native = {
            toGeo=function(x,y) return 50 + y/100000, 30 + x/100000 end,
            localPoint=function(lat,lon) return (lon-30)*100000, (lat-50)*100000 end,
            featuresAt=function() return {{kind='roads',distance=0,feature={tags={highway='residential'}}}} end
          }
          function makePOIs()
            return {
              {id='a',kind='pin',label='Central Station',x=120,y=0},
              {id='b',kind='venue',label='City Hall',x=2200,y=0},
              {id='c',kind='fuel',label='Fuel Stop',x=4200,y=0},
              {id='d',kind='pin',label='Museum',x=7200,y=0},
              {id='e',kind='venue',label='Airport',x=35000,y=0}
            }
          end
        """)
        lua.globals().taxi = lua.execute(SRC.read_text(encoding='utf8'))
        return lua

    def test_dispatch_uses_real_poi_records_and_creates_up_to_five_offers(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          core_environment = {getTimeOfDay=function() return {time=.5} end}
          local weather = function() return {numOfDrops=1, fogDensity=.0004} end
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en', weather)
          local s = taxi.status()
          return #s.orders, s.online, s.phase, s.orders[1].pickupLabel, s.orders[1].label, s.demand, s.orders[1].tier, s.orders[2].tier, s.orders[3].tier
        """)
        count, online, phase, pickup, destination, demand, tier1, tier2, tier3 = out
        self.assertTrue(online)
        self.assertEqual(phase, 'dispatch')
        self.assertGreaterEqual(count, 1)
        self.assertLessEqual(count, 5)
        self.assertTrue(pickup)
        self.assertTrue(destination)
        self.assertGreater(demand, 1.4)  # night + rain + fog
        self.assertEqual((tier1, tier2, tier3), ('Эконом', 'Эконом', 'Эконом'))

    def test_dispatch_keeps_remote_destinations_outside_local_feature_window(self):
        lua = self.lua()
        out = lua.execute("""
          native.featuresAt = function(x)
            if x < 1000 then
              return {{kind='roads',distance=0,feature={tags={highway='residential'}}}}
            end
            return {}
          end
          taxi.setOnline(true)
          local car = {x=0,y=0}
          taxi.step(function() return car end, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          return #taxi.status().orders
        """)
        self.assertGreaterEqual(out, 1)

    def test_pickup_is_moved_to_validated_road_graph_endpoint(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local order = taxi.status().orders[1]
          assert(order)
          assert(taxi.accept(order.id, pos, navigator, native, 'en'))
          local active = taxi.status().active
          navigator.route = {points={0,0,order.x+20,order.y}}
          navigator.state = 'route'
          taxi.step(pos, nil, 1/60, 20, nil, native, navigator, 'en')
          return active.order.x, active.order.y, active.order.pickupRoadValidated
        """)
        self.assertEqual(out, (140, 0, True))


    def test_pickup_route_failure_keeps_order_and_allows_physical_boarding(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local order = taxi.status().orders[1]
          assert(order and taxi.accept(order.id, pos, navigator, native, 'en'))
          -- Simulate a region with map features but no usable road routing graph.
          navigator.state, navigator.route = 'nograph', nil
          local stopped = {length=function() return 0 end}
          taxi.step(pos, stopped, 1/60, 20, nil, native, navigator, 'en')
          local active = taxi.activeOrder()
          assert(active and active.pickupFallback and active.navigationUnavailable == 'nograph')
          local stillActive = taxi.hasActiveOrder()
          -- The fallback point is still the road-validated pickup POI.
          car.x, car.y = order.x, order.y
          for i=1,190 do taxi.step(pos, stopped, 1/60, 21+i/60, nil, native, navigator, 'en') end
          return stillActive, taxi.status().phase, taxi.status().active.phase
        """)
        self.assertEqual(out, (True, 'ride', 'ride'))


    def test_sparse_pickup_route_node_uses_manual_bearing_without_cancel(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local order = taxi.status().orders[1]
          assert(order and taxi.accept(order.id, pos, navigator, native, 'en'))
          -- A valid route graph can still snap to a junction more than 45 m away.
          navigator.route = {points={0,0,order.x+80,order.y}}
          navigator.state = 'route'
          local stopped = {length=function() return 0 end}
          taxi.step(pos, stopped, 1/60, 20, nil, native, navigator, 'en')
          local active = taxi.activeOrder()
          assert(active and active.pickupFallback)
          car.x, car.y = order.x, order.y
          for i=1,190 do taxi.step(pos, stopped, 1/60, 21+i/60, nil, native, navigator, 'en') end
          return taxi.status().phase, taxi.status().active.phase
        """)
        self.assertEqual(out, ('ride', 'ride'))

    def test_accept_pickup_boarding_route_and_payment(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local s = taxi.status()
          assert(#s.orders > 0)
          local id = s.orders[1].id
          assert(taxi.accept(id, pos, navigator, native, 'en'))
          assert(taxi.status().phase == 'pickup')
          navigator.state = 'arrived'
          local v = {length=function() return 0 end}
          for i=1,190 do taxi.step(pos, v, 1/60, 20+i/60, nil, native, navigator, 'en') end
          assert(taxi.status().phase == 'ride')
          local active = taxi.status().active
          navigator.route = {cum={0, 6200}}
          navigator.state = 'route'
          taxi.recordDamage(1)
          taxi.step(pos, v, 1/60, 24, nil, native, navigator, 'en')
          navigator.state = 'arrived'
          -- The road-graph endpoint can be farther than 45 m from the POI centroid.
          car.x, car.y = active.order.destX, active.order.destY
          taxi.step(pos, v, 1/60, 25, nil, native, navigator, 'en')
          car.x = car.x + 200
          for i=1,130 do taxi.step(pos, v, 1/60, 25+i/60, nil, native, navigator, 'en') end
          assert(taxi.status().trips == 0)  -- leaving the arrival spot must not complete the ride
          car.x = active.order.destX
          for i=1,130 do taxi.step(pos, v, 1/60, 28+i/60, nil, native, navigator, 'en') end
          local s = taxi.status()
          return s.phase, s.trips, s.balance, s.lastTrip.rating, s.lastTrip.tip, saved.path, saved.data.version
        """)
        phase, trips, balance, rating, tip, path, version = out
        self.assertEqual(phase, 'dispatch')
        self.assertEqual(trips, 1)
        self.assertGreater(balance, 0)
        self.assertGreaterEqual(rating, 1)
        self.assertLessEqual(rating, 5)
        self.assertGreaterEqual(tip, 0)
        self.assertEqual(path, 'settings/earthng_taxi_save.json')
        self.assertEqual(version, 3)

    def test_dispatch_uses_full_osm_address_and_ignores_one_character_names(self):
        lua = self.lua()
        out = lua.execute("""
          native.featuresAt = function()
            return {
              {kind='roads', distance=0, feature={tags={highway='residential'}}},
              {kind='buildings', feature={tags={
                ['addr:street']='Main Street', ['addr:housenumber']='12', ['addr:city']='Testville'
              }}}
            }
          end
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          local pois = {
            {id='a',kind='fuel',label='S',x=120,y=0},
            {id='b',kind='venue',label='Museum',x=2200,y=0},
            {id='c',kind='fuel',label='Fuel Stop',x=4200,y=0}
          }
          taxi.step(pos, nil, 1/60, 19, pois, native, navigator, 'en')
          local s = taxi.status()
          return s.orders[1].pickupLabel, s.orders[1].label
        """)
        self.assertEqual(out[0], 'Main Street 12, Testville')
        self.assertEqual(out[1], 'Main Street 12, Testville')

    def test_dispatch_prefers_named_nearby_business_over_generic_poi_label(self):
        lua = self.lua()
        out = lua.execute("""
          native.featuresAt = function(x)
            local road = {kind='roads', distance=0, feature={tags={highway='residential'}}}
            if x < 1000 then
              return {road, {kind='points', feature={tags={shop='supermarket', name='Магнит'}}}}
            end
            return {road, {kind='buildings', feature={tags={
              ['addr:street']='Main Street', ['addr:housenumber']='12', ['addr:city']='Testville'
            }}}}
          end
          taxi.setOnline(true)
          local car = {x=0,y=0}
          taxi.step(function() return car end, nil, 1/60, 19, {
            {id='a',kind='pin',label='Объект карты',x=120,y=0},
            {id='b',kind='venue',label='Общественное место',x=2200,y=0},
            {id='c',kind='fuel',label='АЗС',x=4200,y=0}
          }, native, navigator, 'en')
          local s = taxi.status()
          return s.orders[1].pickupLabel, s.orders[1].label
        """)
        self.assertEqual(out[0], 'Магнит')
        self.assertEqual(out[1], 'Main Street 12, Testville')
    def test_boarding_clock_continues_after_navigator_clears_arrival(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setWaitEnabled(true)
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          assert(taxi.accept(taxi.status().orders[1].id, pos, navigator, native, 'en'))
          local active = taxi.status().active
          active.boardingDuration = 10
          local originalTime, clock = os.time, 100
          os.time = function() return clock end
          navigator.state = 'arrived'
          taxi.step(pos, {length=function() return 0 end}, 1/60, 20, nil, native, navigator, 'en')
          assert(taxi.status().active.boardingProgress == 0)
          local fallbackAtArrival = active.pickupFallback
          local resolvedAtArrival = active.pickupRouteResolved
          local boardingStartedAt = active.boardingStartedAt
          navigator.state = 'none' -- navigator removes its pickup target after arrival
          clock = 105
          taxi.step(pos, {length=function() return 0 end}, 1/60, 21, nil, native, navigator, 'en')
          local progress = taxi.status().active.boardingProgress
          clock = 110
          taxi.step(pos, {length=function() return 0 end}, 1/60, 22, nil, native, navigator, 'en')
          taxi.step(pos, {length=function() return 0 end}, 1/60, 22.1, nil, native, navigator, 'en')
          local phase = taxi.status().active.phase
          os.time = originalTime
          return fallbackAtArrival, resolvedAtArrival, boardingStartedAt, progress, phase
        """)
        self.assertEqual(out, (None, True, 100, 0.5, 'ride'))

    def test_moderate_braking_is_not_reported_but_emergency_braking_is(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          local speed = 0
          local velocity = {length=function() return speed end}
          taxi.step(pos, velocity, 1/60, 19, makePOIs(), native, navigator, 'en')
          assert(taxi.accept(taxi.status().orders[1].id, pos, navigator, native, 'en'))
          taxi.step(pos, velocity, 1/60, 20, nil, native, navigator, 'en')
          navigator.state = 'arrived'
          for i=1,190 do taxi.step(pos, velocity, 1/60, 21+i/60, nil, native, navigator, 'en') end
          local active = taxi.status().active
          assert(active and active.phase == 'ride')
          navigator.state = 'route'
          navigator.route = {points={car.x,car.y,active.order.destX,active.order.destY},cum={0,6200}}
          speed = 20
          taxi.step(pos, velocity, 1/60, 25, nil, native, navigator, 'en')
          -- Ordinary firm braking: 6 m/s², must not count.
          for i=1,60 do
            speed = 20 - 6*i/60
            taxi.step(pos, velocity, 1/60, 25+i/60, nil, native, navigator, 'en')
          end
          local moderate = active.hardBrakes
          -- Recover speed, then apply sustained emergency braking at 10 m/s².
          speed = 20
          taxi.step(pos, velocity, 1/60, 27, nil, native, navigator, 'en')
          for i=1,30 do
            speed = 20 - 10*i/60
            taxi.step(pos, velocity, 1/60, 27+i/60, nil, native, navigator, 'en')
          end
          return moderate, active.hardBrakes
        """)
        self.assertEqual(out[0], 0)
        self.assertEqual(out[1], 1)

    def test_stale_arrived_state_at_pickup_does_not_finish_destination_ride(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local order = taxi.status().orders[1]
          assert(order and taxi.accept(order.id, pos, navigator, native, 'en'))
          navigator.route = {points={0,0,order.x+20,order.y}}
          navigator.state = 'route'
          taxi.step(pos, nil, 1/60, 20, nil, native, navigator, 'en')
          navigator.state = 'arrived'
          local stopped = {length=function() return 0 end}
          for i=1,190 do taxi.step(pos, stopped, 1/60, 21+i/60, nil, native, navigator, 'en') end
          -- The destination route is available and validated by the mock navigator.
          local active = taxi.status().active
          assert(active and active.phase == 'ride')
          assert(active.destinationRouting == nil)
          -- Simulate an erroneous/stale arrival while the car is still at pickup.
          navigator.state = 'arrived'
          for i=1,150 do taxi.step(pos, stopped, 1/60, 26+i/60, nil, native, navigator, 'en') end
          local stillActive = taxi.status().active ~= nil
          local tripsAtPickup = taxi.status().trips
          -- Only arrival at the validated destination may finish the trip.
          car.x, car.y = active.order.destX, active.order.destY
          for i=1,130 do taxi.step(pos, stopped, 1/60, 29+i/60, nil, native, navigator, 'en') end
          local s = taxi.status()
          return stillActive, tripsAtPickup, s.trips, s.balance, s.phase
        """)
        self.assertEqual(out[0], True)
        self.assertEqual(out[1], 0)
        self.assertEqual(out[2], 1)
        self.assertGreater(out[3], 0)
        self.assertEqual(out[4], 'dispatch')


    def test_boarding_commits_ride_even_when_destination_route_fails(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local order = taxi.status().orders[1]
          assert(order and taxi.accept(order.id, pos, navigator, native, 'en'))
          taxi.step(pos, nil, 1/60, 20, nil, native, navigator, 'en')
          navigator.state = 'arrived'
          local stopped = {length=function() return 0 end}
          for i=1,190 do taxi.step(pos, stopped, 1/60, 21+i/60, nil, native, navigator, 'en') end
          local active = taxi.status().active
          assert(active and active.phase == 'ride')
          -- Once boarded, even a failed/missing destination route cannot cancel the trip.
          navigator.state = 'noroute'
          taxi.step(pos, stopped, 1/60, 25, nil, native, navigator, 'en')
          local remainsActive = taxi.status().active == active
          local cancelRejected = taxi.cancel(navigator) == false
          car.x, car.y = active.order.destX, active.order.destY
          navigator.state = 'arrived'
          for i=1,130 do taxi.step(pos, stopped, 1/60, 26+i/60, nil, native, navigator, 'en') end
          local s = taxi.status()
          return remainsActive, cancelRejected, s.trips, s.balance, s.phase
        """)
        self.assertEqual(out[0], True)
        self.assertEqual(out[1], True)
        self.assertEqual(out[2], 1)
        self.assertGreater(out[3], 0)
        self.assertEqual(out[4], 'dispatch')

    def test_waiting_setting_and_review_history(self):
        lua = self.lua()
        out = lua.execute('''
          assert(taxi.setWaitEnabled(true))
          taxi.setOnline(true)
          local car = {x=0,y=0}
          local pos = function() return car end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          local order = taxi.status().orders[1]
          assert(taxi.accept(order.id, pos, navigator, native, 'en'))
          local active = taxi.status().active
          active.boardingDuration = 10
          active.boardingStartedAt = 20
          navigator.state = 'arrived'
          taxi.step(pos, nil, 1/60, 30, nil, native, navigator, 'en')
          taxi.step(pos, nil, 1/60, 30.1, nil, native, navigator, 'en')
          assert(taxi.status().active.phase == 'ride')
          assert(taxi.status().active.waitingFee == 25)
          taxi.recordDamage(1)
          navigator.route = {cum={0, 6200}}
          navigator.state = 'arrived'
          active = taxi.status().active
          car.x, car.y = active.order.destX, active.order.destY
          for i=1,130 do taxi.step(pos, {length=function() return 0 end}, 1/60, 31+i/60, nil, native, navigator, 'en') end
          local s = taxi.status()
          return s.waitEnabled, #s.reviews, s.reviews[1].pickup, s.reviews[1].destination,
            #s.reviews[1].violations, s.reviews[1].review ~= nil, s.lastTrip.waitingFee
        ''')
        enabled, count, pickup, destination, violations, has_review, waiting_fee = out
        self.assertTrue(enabled)
        self.assertEqual(count, 1)
        self.assertTrue(pickup)
        self.assertTrue(destination)
        self.assertEqual(violations, 1)
        self.assertTrue(has_review)
        self.assertEqual(waiting_fee, 25)

    def test_cancel_clears_navigation_and_active_order(self):
        lua = self.lua()
        out = lua.execute("""
          taxi.setOnline(true)
          local pos = function() return {x=0,y=0} end
          taxi.step(pos, nil, 1/60, 19, makePOIs(), native, navigator, 'en')
          assert(taxi.accept(taxi.status().orders[1].id, pos, navigator, native, 'en'))
          assert(taxi.cancel(navigator))
          return taxi.status().active == nil, taxi.status().phase, navigator.state
        """)
        self.assertEqual(out, (True, 'dispatch', 'none'))


    def test_bank_persists_savings_loans_tax_insurance_and_licenses(self):
        lua = self.lua()
        out = lua.execute("""
          assert(taxi.financeAction('loan50'))
          assert(taxi.status().balance == 50000)
          assert(taxi.financeAction('insurance'))
          assert(taxi.financeAction('deposit', 2000))
          assert(taxi.financeAction('withdraw', 500))
          assert(taxi.financeAction('taxCompany'))
          assert(taxi.financeAction('license', 'comfort'))
          local s = taxi.status()
          return s.balance, s.finance.savings, s.finance.loan, s.finance.taxMode,
            s.finance.insurance, s.finance.licenses.comfort, #s.finance.transactions,
            saved.path, saved.data.finance.savings, saved.data.finance.loan
        """)
        balance, savings, loan, tax_mode, insurance, comfort, tx_count, path, saved_savings, saved_loan = out
        self.assertEqual(balance, 27500)
        self.assertEqual(savings, 1500)
        self.assertEqual(loan, 50000)
        self.assertEqual(tax_mode, 'company')
        self.assertTrue(insurance)
        self.assertTrue(comfort)
        self.assertGreaterEqual(tx_count, 5)
        self.assertEqual(path, 'settings/earthng_taxi_save.json')
        self.assertEqual(saved_savings, 1500)
        self.assertEqual(saved_loan, 50000)


    def test_savings_interest_accrues_on_game_hour_change(self):
        lua = self.lua()
        out = lua.execute("""
          assert(taxi.financeAction('loan50'))
          assert(taxi.financeAction('deposit', 20000))
          core_environment = {getTimeOfDay=function() return {time=0} end}
          taxi.status() -- establish the first in-game hour
          core_environment.getTimeOfDay = function() return {time=1/24} end
          local s = taxi.status()
          return s.finance.savings, saved.data.finance.savings
        """)
        self.assertEqual(out, (20080, 20080))


    def test_career_licenses_require_progression(self):
        lua = self.lua()
        out = lua.execute("""
          local okBusiness = taxi.financeAction('license', 'business')
          local okComfortPlus = taxi.financeAction('license', 'comfortPlus')
          return okBusiness, okComfortPlus
        """)
        self.assertEqual(out, (False, False))


    def test_wallet_spending_and_refunds_are_persisted(self):
        lua = self.lua()
        out = lua.execute("""
          assert(taxi.financeAction('loan15'))
          assert(taxi.spend(1000, 'Тестовая покупка'))
          assert(taxi.refund(200, 'Возврат'))
          local s = taxi.status()
          return s.balance, s.finance.transactions[1].amount, saved.data.balance
        """)
        self.assertEqual(out, (14200, 200, 14200))


    def test_osago_expires_after_seven_game_days_and_notifies(self):
        lua = self.lua()
        out = lua.execute("""
          core_environment = {getTimeOfDay=function() return {time=0} end}
          assert(taxi.financeAction('loan50'))
          taxi.status()
          assert(taxi.financeAction('insurance'))
          local warning = false
          for i=1,168 do
            local tod = (i / 24) % 1
            core_environment.getTimeOfDay = function() return {time=tod} end
            taxi.status()
          end
          for _, event in ipairs(guihooks.events) do
            local msg = event.data and event.data.msg or ''
            if msg:find('ОСАГО скоро закончится', 1, true) then warning = true end
          end
          return taxi.status().finance.insurance, taxi.status().finance.gameHours, warning
        """)
        self.assertEqual(out, (False, 168, True))


if __name__ == '__main__':
    unittest.main()
