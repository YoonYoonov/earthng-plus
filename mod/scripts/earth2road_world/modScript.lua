-- Keep the performance monitor registered as a manual extension before loading EarthNG.
setExtensionUnloadMode('e2r_performance_monitor', 'manual')
-- Loads the Earth2Road planet extension; it stays idle outside the level e2r_world.
extensions.load('e2r_world')
-- EarthNG for other mods (lua/ge/extensions/earthng.lua, docs/API.md)
extensions.load('earthng')
