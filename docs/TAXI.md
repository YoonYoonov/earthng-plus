# EarthNG Taxi

EarthNG Taxi is an in-game dispatch and ride-economy app for the native EarthNG world.

## Install and open

1. Install the mod as usual and launch a native EarthNG world.
2. Add **EarthNG Taxi** from the in-game UI Apps menu.
3. Press **F9** to show or hide the phone. The key is available as the `EarthNG Taxi: open phone` gameplay action and can be rebound in Controls. F9 is used deliberately because P is BeamNG's default parking-brake toggle.
4. Open the phone and select **Выйти на линию**. Orders are generated from the real POI records in loaded EarthNG scene tiles.

The phone can be collapsed with the minus or close control and dragged by its title bar. Closing the phone does not take the driver offline.

## Orders and routes

Dispatch uses the actual `brandPOIs` records emitted by the EarthNG generator: mapped pins, fuel locations and named venues. Their names are used when the source map has them; unnamed POIs receive a category label. The system does not invent street numbers or claim an exact postal address where the source data has none.

The pickup and destination are converted through the active region's geographic projection. The existing EarthNG navigator calculates the route over the installed routing graphs, including neighbouring installed regions where available. Nearby pickup points come from streamed EarthNG scene POIs; destination choices also use the installed world-map POI index, so longer regional/intercity rides can use real mapped destinations outside the currently streamed tiles. The displayed distance and fare are estimates until the road route is available; the quote is then recalculated from route length.

The driver must reach the pickup route endpoint and remain stopped for three seconds before the passenger is considered aboard. The destination is then sent to the same navigator. A route graph failure cancels the offer cleanly rather than silently paying for a trip that was never routed.

## Economy

- Currency: RUB.
- Economy, Comfort, Business and Intercity tiers are selected from estimated trip length.
- Rush-hour and late-night dispatch multipliers use the in-game TimeOfDay clock and affect the quote.
- Speeding above a mapped OSM maxspeed, repeated hard braking and crash-detection events on the player's vehicle reduce the ride rating. Roads without a mapped speed limit are not assigned an invented legal limit.
- High-rated rides may receive a tip and a careful-driving bonus.
- Balance, lifetime earnings, passenger mileage, completed rides, average rating and best fare are saved to `settings/earthng_taxi_save.json`.

## Data and current limits

Dispatch is intentionally based on POIs in scene tiles currently loaded by EarthNG. It does not query an external geocoder or invent addresses. A destination still has to be close enough to a road in an installed routing graph for the game's router to reach it.

The passenger is represented by a standing 3D pedestrian placed on the nearest segment of EarthNG's generated pedestrian walk graph within 28 m of the pickup POI. The placement is retried while the pickup is active in case the sidewalk graph is still streaming in. This deliberately uses sidewalk geometry rather than placing a person at a building centroid or in a traffic lane. The actor is shown only when the pedestrian graph is active; the pickup route and boarding state still work when pedestrians are disabled. Crash events are read through BeamNG's gameplay crash-detection extension while a passenger is aboard. Weather-based demand and custom recorded audio are not part of this implementation yet. New-order, boarding and payment events use built-in BeamNG UI sound events. Weather-based pricing needs a verified weather-state API and in-game validation; it is not simulated with fake values.
