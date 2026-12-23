-- Extensions loaded by this modScript are manually managed by the world lifecycle.
setExtensionUnloadMode('e2r_world', 'manual')
setExtensionUnloadMode('ui_pause_actions', 'manual')
setExtensionUnloadMode('earthng', 'manual')
setExtensionUnloadMode('e2r_performance_monitor', 'manual')
-- Loads the Earth2Road planet extension; it stays idle outside the level e2r_world.
extensions.load('e2r_world')
-- EarthNG for other mods (lua/ge/extensions/earthng.lua, docs/API.md)
extensions.load('earthng')
