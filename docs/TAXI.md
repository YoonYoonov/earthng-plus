# EarthNG Taxi

EarthNG Taxi is an in-game dispatch and ride-economy app for the native EarthNG world.

## Install and open

1. Install the mod as usual and launch a native EarthNG world.
2. Add **EarthNG Taxi** from the in-game UI Apps menu.
3. Press **F9** to show or hide the phone. The key is available as the `EarthNG Taxi: open phone` gameplay action and can be rebound in Controls. F9 is used deliberately because P is BeamNG's default parking-brake toggle.
4. Open the phone and select **Выйти на линию**. Orders are generated from the real POI records in loaded EarthNG scene tiles.

The phone can be collapsed with the minus or close control and dragged by its title bar. Closing the phone does not take the driver offline.

## Orders and routes

Dispatch uses the actual `brandPOIs` records emitted by the EarthNG generator: mapped pins, fuel locations and named venues. A pickup or destination is offered only when its mapped point is within 12 m of a drivable OSM road; pedestrian-only ways and rail/platform areas are excluded. After the pickup route is built, its actual road-graph endpoint must be within 45 m of the POI. The passenger is then placed beside that validated endpoint rather than at an inaccessible POI centroid. Before boarding is completed, the destination must also produce a real route in the installed routing graph, with its endpoint within 45 m; failed or disconnected destinations are cancelled before the trip begins. Their names are used when the source map has them; unnamed POIs receive a category label. The system does not invent street numbers or claim an exact postal address where the source data has none.

The pickup and destination are converted through the active region's geographic projection. The existing EarthNG navigator calculates the route over the installed routing graphs, including neighbouring installed regions where available. Nearby pickup points come from streamed EarthNG scene POIs; destination choices also use the installed world-map POI index, so longer regional/intercity rides can use real mapped destinations outside the currently streamed tiles. The displayed distance and fare are estimates until the road route is available; the quote is then recalculated from route length.

With passenger waiting disabled, the driver keeps the original three-second stopped boarding. The optional pre-shift passenger-wait setting makes boarding take a random 3–120 real seconds after arrival; the pedestrian walks from the sidewalk to the car during that interval. The first 10 seconds are free, then each full 10-second block adds 25 ₽ (up to 300 ₽). The destination is then sent to the same navigator. A route graph failure cancels the offer cleanly rather than silently paying for a trip that was never routed.

## Economy

- Currency: RUB.
- Economy, Comfort, Business and Intercity tiers are selected from estimated trip length.
- Rush-hour and late-night multipliers use the in-game TimeOfDay clock. Native rain, snow and fog raise demand using EarthNG's existing weather-state adapter.
- Speeding above a mapped OSM maxspeed, repeated hard braking and crash-detection events on the player's vehicle reduce the ride rating. Roads without a mapped speed limit are not assigned an invented legal limit.
- High-rated rides may receive a tip and a careful-driving bonus.
- The phone keeps the latest 20 passenger reviews with pickup/destination, rating, detected violations and a generated passenger comment. Review wording varies by passenger style and specifically names speeding, hard braking or collisions.
- Balance, lifetime earnings, passenger mileage, completed rides, average rating and best fare are saved to `settings/earthng_taxi_save.json`.

## Smartphone bank and career economy

The phone's Bank screen uses the same taxi save file and preserves the original taxi statistics. The finance data is stored under the `finance` object in `settings/earthng_taxi_save.json`; older version 1 and 2 saves without that object are migrated in memory with empty finance defaults.

- Ride payouts are settled as gross fare, tax (4% self-employed or 6% company), aggregator commission (15%), and automatic loan repayment (10% of gross fare while a loan is active). The wallet receives the net amount.
- The player can take one outstanding 15,000 ₽ or 50,000 ₽ loan. Repayment is withheld from later ride payouts until the debt reaches zero.
- Money can be moved between the wallet and a savings account. The savings account earns 0.4% per in-game hour when the native TimeOfDay clock advances.
- OSAGO costs 6,000 ₽ for seven in-game days. The Bank screen shows the remaining game hours and the driver receives a warning 24 game hours before expiry, then an expiry notification.
- Comfort, Comfort+, Business and Intercity VIP career licenses are persistent purchases at 15,000 ₽, 35,000 ₽, 80,000 ₽ and 120,000 ₽. Each license unlocks its corresponding fare tier, and higher licenses require the previous tier.
- Commission-free shift passes and the 10-order Taxi Plus package are purchasable in the Bank screen. Their balances and remaining time/orders persist across restarts.
- The transaction journal is capped at the latest 80 entries to keep the save file bounded.

The phone also exposes an **АЗС** screen. At a mapped EarthNG fuel-service POI, it reads the player's actual BeamNG `energyStorage` tanks, calculates the missing fuel from their energy capacity and fuel density, debits the wallet and fills compatible gasoline or diesel tanks through the same vehicle bridge action used by EarthNG's native service layer. It does not refill the vehicle from anywhere on the map. The AИ-92/95/100 choices are currently different price bands only: BeamNG's generic gasoline energy type does not model octane grade as a separate engine-performance property. Diesel vehicles must choose ДТ.

The phone currently exposes the Taxi, Bank and АЗС screens. Dynamic vehicle repair billing, marketplace inventory, property ownership and property teleport services are not represented as working features yet; those are being integrated against BeamNG's actual vehicle and world APIs rather than shown as decorative buttons.

## Data and current limits

Pickup candidates come from scene POIs in streamed EarthNG tiles; destination candidates additionally come from the installed world-map POI index. Neither source uses an external geocoder, and the mod does not invent addresses. A destination still has to be close enough to a road in an installed routing graph for the game's router to reach it.

The passenger is represented by a standing 3D pedestrian placed on the nearest segment of EarthNG's generated pedestrian walk graph within 28 m of the pickup POI. The placement is retried while the pickup is active in case the sidewalk graph is still streaming in. This deliberately uses sidewalk geometry rather than placing a person at a building centroid or in a traffic lane. The actor is shown only when the pedestrian graph is active; the pickup route and boarding state still work when pedestrians are disabled. Crash events are read through BeamNG's gameplay crash-detection extension while a passenger is aboard. New-order, boarding and payment events use built-in BeamNG UI sound events; custom recorded audio is not bundled.
