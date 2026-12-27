"""Capability-checked adapter for the vendored BeamNG.Earth farfield producer.

The isolated earthfast-farfield extension intentionally does NOT claim the full
upstream earthfast VERSION (currently 703). It exposes the original farfield
entry points only. Install this shim before importing the pristine farfield.py:
it relaxes fast.require only for named farfield capabilities and leaves every
other upstream version check untouched.
"""

_FARFIELD_CAPABILITIES = {
    "the far field's selection": (
        "far_select", "far_select_global", "far_last_global_select",
    ),
    "view_distances": ("view_distances",),
    "far skirt depth": ("far_skirt_depth",),
    "global far tiles": (
        "geo_tile_info", "far_global_coordinates", "far_global_select",
        "far_box_cover", "far_overlap_pairs",
    ),
    "global far geometry": ("far_global_mesh", "far_clip_mesh"),
    "the horizon's radius": ("far_horizon_radius",),
    "far mesh surface sampling": ("far_surface_points",),
    "far grid triangles": ("far_grid_triangles",),
    "far tile geometry": ("far_axes", "far_local_mesh"),
}


def install(fast_module):
    """Patch one imported upstream fast module at the integration boundary."""
    original_require = fast_module.require

    def require(version, what):
        names = _FARFIELD_CAPABILITIES.get(what)
        if names is None:
            return original_require(version, what)
        native = getattr(fast_module, "_ef", None)
        missing = [name for name in names if not callable(getattr(native, name, None))]
        if missing:
            raise fast_module.NativeMissing(
                f"{what} needs the isolated BeamNG.Earth farfield native API; "
                f"missing: {', '.join(missing)}"
            )
        return None

    fast_module.require = require
    return fast_module
