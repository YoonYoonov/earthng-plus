// Isolated native far-terrain API closure from BeamNG.Earth.
// Upstream source remains pristine under ../earthfast/src/.
// Root-only helpers extracted verbatim to root_helpers.rs with source provenance.

#[path = "../earthfast/src/dm.rs"] mod dm;
#[path = "../earthfast/src/par.rs"] mod par;
#[path = "../earthfast/src/geotiles.rs"] mod geotiles;
#[path = "../earthfast/src/levels.rs"] mod levels;
#[path = "../earthfast/src/clearance.rs"] mod clearance;
#[path = "../earthfast/src/farglobal.rs"] mod farglobal;
#[path = "../earthfast/src/farlocal.rs"] mod farlocal;
#[path = "../earthfast/src/farsel.rs"] mod farsel;
#[path = "../earthfast/src/farpvs.rs"] mod farpvs;
#[path = "../earthfast/src/host/mod.rs"] mod host;
#[path = "root_helpers.rs"] mod root_helpers;

pub(crate) use root_helpers::{py_hypot, release, rtin_core, view_distance};

use pyo3::prelude::*;
use pyo3::wrap_pyfunction;

#[pymodule]
fn earthfast(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(root_helpers::view_distances, m)?)?;
    m.add_function(wrap_pyfunction!(geotiles::geo_tile_info, m)?)?;
    m.add_function(wrap_pyfunction!(root_helpers::geodetic_to_enu, m)?)?;
    m.add_function(wrap_pyfunction!(root_helpers::geodetic_to_enu_c, m)?)?;
    m.add_function(wrap_pyfunction!(root_helpers::enu_to_geodetic, m)?)?;
    m.add_function(wrap_pyfunction!(root_helpers::enu_to_geodetic_c, m)?)?;
    farlocal::register(m)?;
    farsel::register(m)?;
    host::register(m)?;
    m.add_function(wrap_pyfunction!(farglobal::far_global_select, m)?)?;
    m.add_function(wrap_pyfunction!(farglobal::far_global_mesh, m)?)?;
    m.add_function(wrap_pyfunction!(farglobal::far_normal_err, m)?)?;
    m.add_function(wrap_pyfunction!(farglobal::far_clip_mesh, m)?)?;
    m.add_function(wrap_pyfunction!(farglobal::far_box_cover, m)?)?;
    m.add_function(wrap_pyfunction!(farglobal::far_overlap_pairs, m)?)?;
    m.add_function(wrap_pyfunction!(farpvs::far_pvs, m)?)?;
    m.add_function(wrap_pyfunction!(farpvs::far_pvs_tex_px, m)?)?;
    m.add_function(wrap_pyfunction!(farpvs::far_pvs_tex_px, m)?)?;
    Ok(())
}
