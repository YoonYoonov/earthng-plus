// Extracted compatibility helpers from the pristine upstream lib.rs.
// Upstream: TecnaGamer/BeamNG.Earth@8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9
// Source file retained unchanged at ../earthfast/src/lib.rs.
// Original algorithms are preserved verbatim below; only module placement changes.

use crate::dm::Dm;
use pyo3::prelude::*;

pub(crate) fn release<T, F>(py: Python<'_>, work: usize, f: F) -> T
where
    F: pyo3::marker::Ungil + FnOnce() -> T,
    T: pyo3::marker::Ungil,
{
    if work >= RELEASE_MIN { py.detach(f) } else { f() }
}

pub pub(crate) fn view_distance(bb: [f64; 4], px: f64, py_: f64, cone: &[f64], penalty: f64) -> f64 {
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


pub pub(crate) fn py_hypot(x: f64, y: f64) -> f64 {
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
