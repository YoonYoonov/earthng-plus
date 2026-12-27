// Extracted compatibility helpers from the pristine upstream lib.rs.
// Upstream: TecnaGamer/BeamNG.Earth@8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9
// Source file retained unchanged at ../earthfast/src/lib.rs.
// Original algorithms are preserved verbatim below; only module placement changes.

use crate::dm::Dm;
use pyo3::prelude::*;

const RELEASE_MIN: usize = 200_000;

pub(crate) fn release<T, F>(py: Python<'_>, work: usize, f: F) -> T
where
    F: pyo3::marker::Ungil + FnOnce() -> T,
    T: pyo3::marker::Ungil,
{
    if work >= RELEASE_MIN { py.detach(f) } else { f() }
}

pub(crate) fn view_distance(bb: [f64; 4], px: f64, py_: f64, cone: &[f64], penalty: f64) -> f64 {
    let (x0, y0, x1, y1) = (bb[0], bb[1], bb[2], bb[3]);
    let dx = (x0 - px).max(0.0).max(px - x1);
    let dy = (y0 - py_).max(0.0).max(py_ - y1);
    let d = dx.dhypot(dy);
    if cone.len() == 8 {
        if d <= 0.0 {
            return d;
        }
        let (cx, cy, cz) = ((x0 + x1) / 2.0 - cone[0], (y0 + y1) / 2.0 - cone[1], cone[7] - cone[2]);
        let r = (cx * cx + cy * cy + cz * cz).sqrt();
        // (the tile's corner nearest the cone's axis counts too: half its diagonal as an angle at r)
        let slack = ((x1 - x0) * std::f64::consts::FRAC_1_SQRT_2 / r.max(1.0)).min(1.0).dasin();
        let c = ((cx * cone[3] + cy * cone[4] + cz * cone[5]) / r.max(1e-9)).clamp(-1.0, 1.0);
        return if c.dacos() - slack <= cone[6].clamp(-1.0, 1.0).dacos() { d } else { d * penalty };
    }
    if cone.len() != 5 || d <= 0.0 {
        return d;
    }
    let (cx, cy) = ((x0 + x1) / 2.0 - cone[0], (y0 + y1) / 2.0 - cone[1]);
    let r = cx.dhypot(cy);
    if r <= x1 - x0 || (cx * cone[2] + cy * cone[3]) / r >= cone[4] { d } else { d * penalty }
}

pub(crate) fn rtin_core(hv: &[f64], n: usize, max_err: f64) -> (Vec<[i64; 3]>, Vec<f64>, f64) {
    let t = n - 1;

        let at = |x: usize, y: usize| hv[y * n + x];
        let num = t * t * 2 - 2;
        let parents = num - t * t;
        let mut coords = vec![0usize; num * 4];
        for i in 0..num {
            let mut id = i + 2;
            let (mut ax, mut ay, mut bx, mut by, mut cx, mut cy);
            if id & 1 != 0 {
                ax = 0; ay = 0; bx = t; by = t; cx = t; cy = 0;
            } else {
                ax = t; ay = t; bx = 0; by = 0; cx = 0; cy = t;
            }
            id >>= 1;
            while id > 1 {
                let (mx, my) = ((ax + bx) >> 1, (ay + by) >> 1);
                if id & 1 != 0 {
                    bx = ax; by = ay; ax = cx; ay = cy;
                } else {
                    ax = bx; ay = by; bx = cx; by = cy;
                }
                cx = mx; cy = my;
                id >>= 1;
            }
            coords[i * 4..i * 4 + 4].copy_from_slice(&[ax, ay, bx, by]);
        }
        let mut errors = vec![0f64; n * n];
        for i in (0..num).rev() {
            let (ax, ay, bx, by) = (coords[i * 4], coords[i * 4 + 1], coords[i * 4 + 2], coords[i * 4 + 3]);
            let (mx, my) = ((ax + bx) >> 1, (ay + by) >> 1);
            let cx = (mx + my) as isize - ay as isize;
            let cy = (my + ax) as isize - mx as isize;
            let mid = my * n + mx;
            // the triangle's true error: every grid point inside it against its plane (the hypotenuse midpoint alone
            // let big flat triangles reach up a wall's step: spikes in front of the McGraw-Graben's walls, 2026-10-22)
            let (cxu, cyu) = (cx as usize, cy as usize);
            let (za, zb, zc) = (at(ax, ay), at(bx, by), at(cxu, cyu));
            let (fax, fay, fbx, fby, fcx, fcy) = (ax as f64, ay as f64, bx as f64, by as f64, cx as f64, cy as f64);
            let det = (fbx - fax) * (fcy - fay) - (fby - fay) * (fcx - fax);
            let mut e = 0f64;
            if det != 0.0 {
                let (x0, x1) = (ax.min(bx).min(cxu), ax.max(bx).max(cxu));
                let (y0, y1) = (ay.min(by).min(cyu), ay.max(by).max(cyu));
                for y in y0..=y1 {
                    for x in x0..=x1 {
                        let (fx, fy) = (x as f64, y as f64);
                        let w1 = ((fx - fax) * (fcy - fay) - (fy - fay) * (fcx - fax)) / det;
                        let w2 = ((fbx - fax) * (fy - fay) - (fby - fay) * (fx - fax)) / det;
                        let w0 = 1.0 - w1 - w2;
                        if w0 < -1e-9 || w1 < -1e-9 || w2 < -1e-9 { continue; }
                        let d = (w0 * za + w1 * zb + w2 * zc - hv[y * n + x]).abs();
                        if d > e { e = d; }
                    }
                }
            }
            if e > errors[mid] { errors[mid] = e; }
            if i < parents {
                let (cx, cy) = (cx as usize, cy as usize);
                let l = ((ay + cy) >> 1) * n + ((ax + cx) >> 1);
                let r = ((by + cy) >> 1) * n + ((bx + cx) >> 1);
                errors[mid] = errors[mid].max(errors[l]).max(errors[r]);
            }
        }
        let mut tris: Vec<[i64; 3]> = Vec::new();
        let mut surf = vec![f64::NAN; n * n];
        let mut stack = vec![(0usize, 0usize, t, t, t, 0usize), (t, t, 0, 0, 0, t)];
        while let Some((ax, ay, bx, by, cx, cy)) = stack.pop() {
            let (mx, my) = ((ax + bx) >> 1, (ay + by) >> 1);
            let leg = (ax as isize - cx as isize).abs() + (ay as isize - cy as isize).abs();
            if leg > 1 && errors[my * n + mx] > max_err {
                stack.push((cx, cy, ax, ay, mx, my));
                stack.push((bx, by, cx, cy, mx, my));
                continue;
            }
            let p = [(ax, ay), (bx, by), (cx, cy)];
            let z = [at(ax, ay), at(bx, by), at(cx, cy)];
            let cross = (bx as f64 - ax as f64) * (cy as f64 - ay as f64) - (by as f64 - ay as f64) * (cx as f64 - ax as f64);
            let idx = |k: usize| (p[k].1 * n + p[k].0) as i64;
            tris.push(if cross > 0.0 { [idx(0), idx(1), idx(2)] } else { [idx(0), idx(2), idx(1)] });
            // the plane over the grid points of this triangle (barycentric; edges shared, the same value both sides)
            let (x0, x1) = (ax.min(bx).min(cx), ax.max(bx).max(cx));
            let (y0, y1) = (ay.min(by).min(cy), ay.max(by).max(cy));
            let det = cross;
            for y in y0..=y1 {
                for x in x0..=x1 {
                    let (fx, fy) = (x as f64, y as f64);
                    let w1 = ((fx - ax as f64) * (cy as f64 - ay as f64) - (fy - ay as f64) * (cx as f64 - ax as f64)) / det;
                    let w2 = ((bx as f64 - ax as f64) * (fy - ay as f64) - (by as f64 - ay as f64) * (fx - ax as f64)) / det;
                    let w0 = 1.0 - w1 - w2;
                    if w0 < -1e-9 || w1 < -1e-9 || w2 < -1e-9 { continue; }
                    surf[y * n + x] = w0 * z[0] + w1 * z[1] + w2 * z[2];
                }
            }
        }
        let mut worst = 0f64;
        for k in 0..n * n {
            worst = worst.max((surf[k] - hv[k]).abs());
        }
        (tris, surf, worst)
}


pub(crate) fn py_hypot(x: f64, y: f64) -> f64 {
    let (ax, ay) = (x.abs(), y.abs());
    if ax.is_infinite() || ay.is_infinite() {
        return f64::INFINITY;
    }
    if ax.is_nan() || ay.is_nan() {
        return f64::NAN;
    }
    let max = ax.max(ay);
    if max == 0.0 {
        return max;
    }
    let max_e = frexp_exp(max);
    if max_e < -1023 {
        return f64::MIN_POSITIVE * py_hypot(ax / f64::MIN_POSITIVE, ay / f64::MIN_POSITIVE);
    }
    let scale = ldexp1(-max_e);
    let dl_mul = |a: f64, b: f64| { let z = a * b; (z, a.dmul_add(b, -z)) };
    let dl_fast_sum = |a: f64, b: f64| { let s = a + b; let z = s - a; (s, b - z) };
    let (mut csum, mut frac1, mut frac2) = (1.0f64, 0.0f64, 0.0f64);
    for v in [ax, ay] {
        let x = v * scale;
        let (hi, lo) = dl_mul(x, x);
        let (s, e) = dl_fast_sum(csum, hi);
        csum = s;
        frac1 += lo;
        frac2 += e;
    }
    let mut h = (csum - 1.0 + (frac1 + frac2)).sqrt();
    let (hi, lo) = dl_mul(-h, h);
    let (s, e) = dl_fast_sum(csum, hi);
    csum = s;
    frac1 += lo;
    frac2 += e;
    let x = csum - 1.0 + (frac1 + frac2);
    h += x / (2.0 * h);
    h / scale
}


pub(crate) fn frexp_exp(x: f64) -> i32 {
    let bits = x.to_bits();
    let e = ((bits >> 52) & 0x7ff) as i32;
    if e == 0 {
        // subnormal: normalise first
        let y = x * f64::from_bits(0x4350000000000000);  // 2^54
        return frexp_exp(y) - 54;
    }
    e - 1022
}

/// ldexp(1.0, e) for the exponents vector_norm uses (-1022 ..= 1024).
pub(crate) fn ldexp1(e: i32) -> f64 {
    if e >= -1022 && e <= 1023 {
        f64::from_bits(((e + 1023) as u64) << 52)
    } else if e > 1023 {
        f64::INFINITY
    } else if e >= -1074 {
        f64::from_bits(1u64 << (e + 1074))          // (subnormal: 2^-1024 for a max near f64::MAX)
    } else {
        0.0
    }
}


// Exact upstream WGS84 ENU frame helpers and vector kernels from earthfast/src/lib.rs.
// Upstream revision: 8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9. Function bodies and numerical operation order are retained.
use numpy::{IntoPyArray, PyArray1, PyReadonlyArray1, PyReadonlyArray2};

/// geodesy.EnuFrame.geodetic_to_enu's maths for one point (lat, lon degrees, h m): WGS84 to ECEF, then into the frame
/// (origin (3,) ECEF, rot (3, 3) rows E, N, U). The one copy every entry below uses (their numbers the same).
#[inline]
fn g2e_one(lat: f64, lon: f64, hv: f64, o: &[f64; 3], r: &[[f64; 3]; 3]) -> (f64, f64, f64) {
    const A: f64 = 6378137.0;
    const F: f64 = 1.0 / 298.257223563;
    const E2: f64 = F * (2.0 - F);
    let (phi, lam) = (lat.to_radians(), lon.to_radians());
    let (sl, cl) = (phi.dsin(), phi.dcos());
    let nr = A / (1.0 - E2 * sl * sl).sqrt();
    let rr = (nr + hv) * cl;
    let x = rr * lam.dcos() - o[0];
    let y = rr * lam.dsin() - o[1];
    let z = (nr * (1.0 - E2) + hv) * sl - o[2];
    (r[0][0] * x + r[0][1] * y + r[0][2] * z, r[1][0] * x + r[1][1] * y + r[1][2] * z,
     r[2][0] * x + r[2][1] * y + r[2][2] * z)
}

/// geodesy.EnuFrame.enu_to_geodetic's maths for one point: ENU (e, n, u) -> ECEF through the frame -> (lat, lon, h)
/// by Heikkinen's closed form (the polar axis included).
#[inline]
fn e2g_one(ev: f64, nv: f64, uv: f64, o: &[f64; 3], r: &[[f64; 3]; 3]) -> (f64, f64, f64) {
    const A: f64 = 6378137.0;
    const F: f64 = 1.0 / 298.257223563;
    const B: f64 = A * (1.0 - F);
    const E2: f64 = F * (2.0 - F);
    const EP2: f64 = E2 / (1.0 - E2);
    let x = o[0] + r[0][0] * ev + r[1][0] * nv + r[2][0] * uv;
    let y = o[1] + r[0][1] * ev + r[1][1] * nv + r[2][1] * uv;
    let z = o[2] + r[0][2] * ev + r[1][2] * nv + r[2][2] * uv;
    let p2 = x * x + y * y;
    let p = p2.sqrt();
    let z2 = z * z;
    let (la, h);
    if p < 1e-6 {
        la = if z >= 0.0 { 90.0 } else { -90.0 };
        h = z.abs() - B;
    } else {
        let f_ = 54.0 * B * B * z2;
        let g = p2 + (1.0 - E2) * z2 - E2 * (A * A - B * B);
        let c = E2 * E2 * f_ * p2 / (g * g * g);
        let s = (1.0 + c + (c * c + 2.0 * c).sqrt()).dcbrt();
        let k = s + 1.0 + 1.0 / s;
        let pp = f_ / (3.0 * k * k * g * g);
        let q = (1.0 + 2.0 * E2 * E2 * pp).sqrt();
        let r0 = -pp * E2 * p / (1.0 + q)
            + (0.5 * A * A * (1.0 + 1.0 / q) - pp * (1.0 - E2) * z2 / (q * (1.0 + q)) - 0.5 * pp * p2).max(0.0).sqrt();
        let t = (p - E2 * r0) * (p - E2 * r0);
        let uu = (t + z2).sqrt();
        let vv = (t + (1.0 - E2) * z2).sqrt();
        let z0 = B * B * z / (A * vv);
        h = uu * (1.0 - B * B / (A * vv));
        la = (z + EP2 * z0).datan2(p).to_degrees();
    }
    (la, y.datan2(x).to_degrees(), h)
}

fn frame_of(origin: &PyReadonlyArray1<'_, f64>, rot: &PyReadonlyArray2<'_, f64>) -> PyResult<([f64; 3], [[f64; 3]; 3])> {
    let (o, r) = (origin.as_array(), rot.as_array());
    if o.len() < 3 || r.nrows() < 3 || r.ncols() < 3 {
        return Err(pyo3::exceptions::PyValueError::new_err("a frame: origin (3,), rot (3, 3)"));
    }
    Ok(([o[0], o[1], o[2]], [[r[[0, 0]], r[[0, 1]], r[[0, 2]]], [r[[1, 0]], r[[1, 1]], r[[1, 2]]],
                             [r[[2, 0]], r[[2, 1]], r[[2, 2]]]]))
}

type Three<'py> = (Bound<'py, PyArray1<f64>>, Bound<'py, PyArray1<f64>>, Bound<'py, PyArray1<f64>>);

/// (x, y, z) of every point i by one(a[i], b[i], c(i)), the GIL let go for long lists.
fn three<'py, C, O>(py: Python<'py>, a: numpy::ndarray::ArrayView1<f64>, b: numpy::ndarray::ArrayView1<f64>, c: C,
                    cost: usize, one: O) -> Three<'py>
where
    C: Fn(usize) -> f64 + Sync,
    O: Fn(f64, f64, f64) -> (f64, f64, f64) + Sync,
{
    let n = a.len();
    let (x, y, z) = release(py, n * cost, || {
        let (mut x, mut y, mut z) = (Vec::with_capacity(n), Vec::with_capacity(n), Vec::with_capacity(n));
        for i in 0..n {
            let v = one(a[i], b[i], c(i));
            x.push(v.0);
            y.push(v.1);
            z.push(v.2);
        }
        (x, y, z)
    });
    (x.into_pyarray(py), y.into_pyarray(py), z.into_pyarray(py))
}

/// geodesy.EnuFrame.geodetic_to_enu for 1-D lat, lon, h (degrees, metres): WGS84 to ECEF, then into the frame
/// (origin (3,) ECEF, rot (3, 3) rows E, N, U). -> (e, n, u).
#[pyfunction]
pub(crate) fn geodetic_to_enu<'py>(py: Python<'py>, lat: PyReadonlyArray1<'py, f64>, lon: PyReadonlyArray1<'py, f64>,
                        h: PyReadonlyArray1<'py, f64>, origin: PyReadonlyArray1<'py, f64>,
                        rot: PyReadonlyArray2<'py, f64>) -> PyResult<Three<'py>> {
    let (o, r) = frame_of(&origin, &rot)?;
    let (la, lo, hh) = (lat.as_array(), lon.as_array(), h.as_array());
    if lo.len() != la.len() || hh.len() != la.len() {
        return Err(pyo3::exceptions::PyValueError::new_err("geodetic_to_enu: arrays of different lengths"));
    }
    Ok(three(py, la, lo, |i| hh[i], 40, |a, b, c| g2e_one(a, b, c, &o, &r)))
}

/// geodetic_to_enu with one height for every point (geodesy._rust3's common call: the same numbers, no array of
/// heights made and broadcast for it).
#[pyfunction]
pub(crate) fn geodetic_to_enu_c<'py>(py: Python<'py>, lat: PyReadonlyArray1<'py, f64>, lon: PyReadonlyArray1<'py, f64>, h: f64,
                          origin: PyReadonlyArray1<'py, f64>, rot: PyReadonlyArray2<'py, f64>)
                          -> PyResult<Three<'py>> {
    let (o, r) = frame_of(&origin, &rot)?;
    let (la, lo) = (lat.as_array(), lon.as_array());
    if lo.len() != la.len() {
        return Err(pyo3::exceptions::PyValueError::new_err("geodetic_to_enu_c: arrays of different lengths"));
    }
    Ok(three(py, la, lo, |_| h, 40, |a, b, c| g2e_one(a, b, c, &o, &r)))
}

/// geodesy.EnuFrame.enu_to_geodetic for point lists: ENU (e, n, u) -> ECEF through the frame (origin, rot rows =
/// E, N, U in ECEF) -> (lat, lon, h) by Heikkinen's closed form, the same float64 maths as geodesy.ecef_to_geodetic
/// (the polar axis included), without the GIL. The ground-ahead / far-tile threads made many small numpy calls.
#[pyfunction]
pub(crate) fn enu_to_geodetic<'py>(py: Python<'py>, e: PyReadonlyArray1<'py, f64>, n: PyReadonlyArray1<'py, f64>,
                        u: PyReadonlyArray1<'py, f64>, origin: PyReadonlyArray1<'py, f64>,
                        rot: PyReadonlyArray2<'py, f64>) -> PyResult<Three<'py>> {
    let (o, r) = frame_of(&origin, &rot)?;
    let (ea, na, ua) = (e.as_array(), n.as_array(), u.as_array());
    if na.len() != ea.len() || ua.len() != ea.len() {
        return Err(pyo3::exceptions::PyValueError::new_err("enu_to_geodetic: arrays of different lengths"));
    }
    Ok(three(py, ea, na, |i| ua[i], 60, |a, b, c| e2g_one(a, b, c, &o, &r)))
}

/// enu_to_geodetic with one up value for every point (geodesy._rust3's common call).
#[pyfunction]
pub(crate) fn enu_to_geodetic_c<'py>(py: Python<'py>, e: PyReadonlyArray1<'py, f64>, n: PyReadonlyArray1<'py, f64>, u: f64,
                          origin: PyReadonlyArray1<'py, f64>, rot: PyReadonlyArray2<'py, f64>)
                          -> PyResult<Three<'py>> {
    let (o, r) = frame_of(&origin, &rot)?;
    let (ea, na) = (e.as_array(), n.as_array());
    if na.len() != ea.len() {
        return Err(pyo3::exceptions::PyValueError::new_err("enu_to_geodetic_c: arrays of different lengths"));
    }
    Ok(three(py, ea, na, |_| u, 60, |a, b, c| e2g_one(a, b, c, &o, &r)))
}


// Exact upstream vectorized farfield view-priority function.
/// farfield.view_distance for many tiles: bboxes (n, 4) [x0, y0, x1, y1]; the horizontal distance from (px, py) to
/// each footprint, times `penalty` when the tile's centre is outside the view cone (cone = [cx, cy, fx, fy, cosmax]
/// with a unit forward; empty: no cone) and farther from the camera than its own width. The build queue's order.
/// A 3D cone (the 3D map, 2026-11-07: a tilted view built the ground under the camera, off the screen, before the
/// far half of the screen): cone = [cx, cy, cz, fx, fy, fz, cosmax, gz], the tile's centre at height gz; a tile
/// holding (px, py) (the view's target) always counts as in view.
#[pyfunction]
pub(crate) fn view_distances<'py>(py: Python<'py>, bboxes: PyReadonlyArray2<'py, f64>, px: f64, py_: f64, cone: Vec<f64>,
                       penalty: f64) -> Bound<'py, PyArray1<f64>> {
    let b = bboxes.as_array();
    let n = b.shape()[0];
    let out: Vec<f64> = release(py, n * cone.len().max(1), || {
        (0..n).map(|k| view_distance([b[[k, 0]], b[[k, 1]], b[[k, 2]], b[[k, 3]]], px, py_, &cone, penalty)).collect()
    });
    numpy::ndarray::Array1::from(out).into_pyarray(py)
}


#[cfg(test)]
mod upstream_enu_tests {
    use super::{e2g_one, g2e_one};

    #[test]
    fn wgs84_enu_forward_inverse_round_trip() {
        // WGS84 equator frame at (0°, 0°, 0 m): E, N, U rows in ECEF.
        let origin = [6_378_137.0, 0.0, 0.0];
        let rot = [[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]];
        let (e, n, u) = g2e_one(0.0, 0.01, 10.0, &origin, &rot);
        let (lat, lon, h) = e2g_one(e, n, u, &origin, &rot);
        assert!(lat.abs() < 1e-10, "latitude round-trip: {lat}");
        assert!((lon - 0.01).abs() < 1e-10, "longitude round-trip: {lon}");
        assert!((h - 10.0).abs() < 1e-5, "height round-trip: {h}");
    }
}
