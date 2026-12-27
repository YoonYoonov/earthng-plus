// Minimal host-state closure for the offline farfield producer.
// Original modules are included verbatim from the pinned upstream snapshot.
// No Host listener, socket accept loop, Wire transport, or companion server is started.

use pyo3::prelude::*;

#[pyclass(module = "earthfast", frozen)]
pub struct Wire {
    core: WireCore,
}

// farstate::conn_send retains its original optional Wire fast-path. The offline
// producer never constructs a network Wire, so this sentinel can never match
// a runtime connection. The original Python writer fallback remains available.
struct WireCore;

impl WireCore {
    fn is_closing(&self) -> bool { true }
    fn pending(&self) -> usize { usize::MAX }
    fn write(&self, _data: &[u8]) {}
}

#[path = "../earthfast/src/host/pyjson.rs"] mod pyjson;
#[path = "../earthfast/src/host/msgs.rs"] mod msgs;
#[path = "../earthfast/src/host/restore_tiles.rs"] mod restore_tiles;
#[path = "../earthfast/src/host/restore.rs"] mod restore;
#[path = "../earthfast/src/host/farselect.rs"] mod farselect;
#[path = "../earthfast/src/host/farstate.rs"] mod farstate;

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    farstate::register(m)
}
