//! Adaptive far-terrain triangulation, ported from BeamNG.Earth's RTIN kernel.
//!
//! Reference: TecnaGamer/BeamNG.Earth, native/earthfast/src/lib.rs,
//! commit 8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b (MIT; see
//! third_party/beamng-earth/LICENSE).
//!
//! A 4-8 right-triangulated irregular network over a (2^k + 1)^2 height grid.
//! Unlike midpoint-only Martini error, each candidate triangle is checked against
//! every source grid point it contains. The resulting mesh stays within max_error
//! metres of the source samples and has no T-junctions.


/// Evaluate the alternating split45 surface at a fractional grid coordinate.
/// This is the same triangle selection used by the upstream far-field surface sampler.
pub fn surface_at_split45(grid: &[f64], n: usize, gx: f64, gy: f64) -> Result<f64, &'static str> {
    if n < 2 || n > 513 || grid.len() != n * n || !gx.is_finite() || !gy.is_finite() {
        return Err("invalid split45 surface grid or coordinate");
    }
    let last = (n - 2) as isize;
    let i = (gx.floor() as isize).clamp(0, last) as usize;
    let j = (gy.floor() as isize).clamp(0, last) as usize;
    let (a, b) = (gx - i as f64, gy - j as f64);
    let sw = j * n + i;
    let (se, nw, ne) = (sw + 1, sw + n, sw + n + 1);
    let (base, dx, dy, a, b) = if (i + j) % 2 == 0 {
        if a >= b {
            (sw, (se, sw), (ne, se), a, b)
        } else {
            (sw, (ne, nw), (nw, sw), a, b)
        }
    } else if a + b <= 1.0 {
        (sw, (se, sw), (nw, sw), a, b)
    } else {
        (ne, (nw, ne), (se, ne), 1.0 - a, 1.0 - b)
    };
    Ok(grid[base] + a * (grid[dx.0] - grid[dx.1]) + b * (grid[dy.0] - grid[dy.1]))
}

/// Maximum vertical deviation projected onto the local surface normal.
/// On steep terrain this measures the apparent sideways face displacement.
pub fn normal_error(reference: &[f64], model: &[f64], n: usize, spacing: f64) -> Result<f64, &'static str> {
    if n < 2 || n > 513 || reference.len() != n * n || model.len() != n * n || !spacing.is_finite() || spacing <= 0.0 {
        return Err("normal error expects matching square grids and positive spacing");
    }
    let mut worst = 0.0f64;
    for j in 0..n {
        let (j0, j1) = (j.saturating_sub(1), (j + 1).min(n - 1));
        for i in 0..n {
            let k = j * n + i;
            let delta = (reference[k] - model[k]).abs();
            if delta <= worst { continue; }
            let (i0, i1) = (i.saturating_sub(1), (i + 1).min(n - 1));
            let gx = (model[j * n + i1] - model[j * n + i0]) / ((i1 - i0) as f64 * spacing);
            let gy = (model[j1 * n + i] - model[j0 * n + i]) / ((j1 - j0) as f64 * spacing);
            worst = worst.max(delta / (1.0 + gx * gx + gy * gy).sqrt());
        }
    }
    Ok(worst)
}

/// Upstream skirt rule: at least 2 m, 2% of tile width, or 2.5 times
/// vertical mesh error plus 1 m, whichever is greatest.
pub fn skirt_depth(size: f64, error: f64) -> Result<f64, &'static str> {
    if !size.is_finite() || size <= 0.0 || !error.is_finite() || error < 0.0 {
        return Err("invalid far tile size or geometric error");
    }
    Ok(2.0f64.max(0.02 * size).max(2.5 * error + 1.0))
}

/// Build an adaptive RTIN mesh.
///
/// heights is row-major, south-to-north, with n*n finite DEM samples.
/// Triangle indices address the original grid (row*n + column) and are
/// counter-clockwise when viewed from +Z. surface contains the piecewise
/// planar mesh height at every source grid point.
///
/// The input lattice must be square with n - 1 a power of two.
pub fn build(heights: &[f64], n: usize, max_error: f64) -> Result<(Vec<[u32; 3]>, Vec<f64>, f64), &'static str> {
    if n < 3 || n > 257 || !(n - 1).is_power_of_two() {
        return Err("RTIN grid edge must be a power of two");
    }
    if heights.len() != n * n {
        return Err("RTIN height grid dimensions do not match");
    }
    if !max_error.is_finite() || max_error < 0.0 {
        return Err("RTIN error tolerance must be finite and non-negative");
    }
    if heights.iter().any(|h| !h.is_finite()) {
        return Err("RTIN heights must be finite");
    }

    let cells = n - 1;
    let count = 2 * cells * cells - 2;
    let parents = count - cells * cells;
    let mut coords = vec![0usize; count * 4];

    for i in 0..count {
        let mut id = i + 2;
        let (mut ax, mut ay, mut bx, mut by, mut cx, mut cy);
        if id & 1 != 0 {
            ax = 0; ay = 0; bx = cells; by = cells; cx = cells; cy = 0;
        } else {
            ax = cells; ay = cells; bx = 0; by = 0; cx = 0; cy = cells;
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

    let at = |x: usize, y: usize| heights[y * n + x];
    let mut errors = vec![0.0f64; n * n];

    // Bottom-up true error: inspect all lattice samples inside each triangle,
    // then propagate child errors to the parent so refinement is crack-free.
    for i in (0..count).rev() {
        let (ax, ay, bx, by) = (coords[i * 4], coords[i * 4 + 1], coords[i * 4 + 2], coords[i * 4 + 3]);
        let (mx, my) = ((ax + bx) >> 1, (ay + by) >> 1);
        let cx = (mx as isize + my as isize) - ay as isize;
        let cy = (my as isize + ax as isize) - mx as isize;
        let (cx, cy) = (cx as usize, cy as usize);
        let mid = my * n + mx;
        let (za, zb, zc) = (at(ax, ay), at(bx, by), at(cx, cy));
        let (fax, fay, fbx, fby, fcx, fcy) = (ax as f64, ay as f64, bx as f64, by as f64, cx as f64, cy as f64);
        let det = (fbx - fax) * (fcy - fay) - (fby - fay) * (fcx - fax);
        let mut error = 0.0f64;
        if det != 0.0 {
            let (x0, x1) = (ax.min(bx).min(cx), ax.max(bx).max(cx));
            let (y0, y1) = (ay.min(by).min(cy), ay.max(by).max(cy));
            for y in y0..=y1 {
                for x in x0..=x1 {
                    let (fx, fy) = (x as f64, y as f64);
                    let w1 = ((fx - fax) * (fcy - fay) - (fy - fay) * (fcx - fax)) / det;
                    let w2 = ((fbx - fax) * (fy - fay) - (fby - fay) * (fx - fax)) / det;
                    let w0 = 1.0 - w1 - w2;
                    if w0 < -1e-9 || w1 < -1e-9 || w2 < -1e-9 { continue; }
                    error = error.max((w0 * za + w1 * zb + w2 * zc - at(x, y)).abs());
                }
            }
        }
        errors[mid] = errors[mid].max(error);
        if i < parents {
            let left = ((ay + cy) >> 1) * n + ((ax + cx) >> 1);
            let right = ((by + cy) >> 1) * n + ((bx + cx) >> 1);
            errors[mid] = errors[mid].max(errors[left]).max(errors[right]);
        }
    }

    let mut triangles = Vec::new();
    let mut surface = vec![f64::NAN; n * n];
    let mut stack = vec![(0usize, 0usize, cells, cells, cells, 0usize),
                         (cells, cells, 0usize, 0usize, 0usize, cells)];
    while let Some((ax, ay, bx, by, cx, cy)) = stack.pop() {
        let (mx, my) = ((ax + bx) >> 1, (ay + by) >> 1);
        let leg = ax.abs_diff(cx) + ay.abs_diff(cy);
        if leg > 1 && errors[my * n + mx] > max_error {
            stack.push((cx, cy, ax, ay, mx, my));
            stack.push((bx, by, cx, cy, mx, my));
            continue;
        }
        let points = [(ax, ay), (bx, by), (cx, cy)];
        let z = [at(ax, ay), at(bx, by), at(cx, cy)];
        let cross = (bx as f64 - ax as f64) * (cy as f64 - ay as f64)
            - (by as f64 - ay as f64) * (cx as f64 - ax as f64);
        let index = |k: usize| (points[k].1 * n + points[k].0) as u32;
        triangles.push(if cross > 0.0 { [index(0), index(1), index(2)] } else { [index(0), index(2), index(1)] });

        let (x0, x1) = (ax.min(bx).min(cx), ax.max(bx).max(cx));
        let (y0, y1) = (ay.min(by).min(cy), ay.max(by).max(cy));
        for y in y0..=y1 {
            for x in x0..=x1 {
                let (fx, fy) = (x as f64, y as f64);
                let det = cross;
                let w1 = ((fx - ax as f64) * (cy as f64 - ay as f64)
                    - (fy - ay as f64) * (cx as f64 - ax as f64)) / det;
                let w2 = ((bx as f64 - ax as f64) * (fy - ay as f64)
                    - (by as f64 - ay as f64) * (fx - ax as f64)) / det;
                let w0 = 1.0 - w1 - w2;
                if w0 < -1e-9 || w1 < -1e-9 || w2 < -1e-9 { continue; }
                surface[y * n + x] = w0 * z[0] + w1 * z[1] + w2 * z[2];
            }
        }
    }
    let worst = surface.iter().zip(heights).fold(0.0f64, |m, (s, h)| m.max((s - h).abs()));
    if surface.iter().any(|v| !v.is_finite()) {
        return Err("RTIN did not cover the complete height grid");
    }
    Ok((triangles, surface, worst))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn grid(n: usize, f: impl Fn(f64, f64) -> f64) -> Vec<f64> {
        let mut out = Vec::with_capacity(n * n);
        for y in 0..n {
            for x in 0..n {
                out.push(f(x as f64, y as f64));
            }
        }
        out
    }


    #[test]
    fn split45_sampler_uses_both_diagonal_patterns() {
        let h: Vec<f64> = (0..16).map(|k| k as f64).collect();
        let a = surface_at_split45(&h, 4, 0.75, 0.25).unwrap();
        let b = surface_at_split45(&h, 4, 1.25, 0.75).unwrap();
        assert!(a.is_finite() && b.is_finite());
        assert!(surface_at_split45(&h, 4, f64::NAN, 0.0).is_err());
    }

    #[test]
    fn normal_error_and_skirt_follow_upstream_contract() {
        let reference = vec![10.0; 9];
        let flat = vec![0.0; 9];
        assert!((normal_error(&reference, &flat, 3, 1.0).unwrap() - 10.0).abs() < 1e-10);
        let steep = vec![0.0, 0.0, 0.0, 100.0, 100.0, 100.0, 200.0, 200.0, 200.0];
        let error = normal_error(&reference, &steep, 3, 1.0).unwrap();
        assert!(error < 10.0);
        assert!((skirt_depth(256.0, 0.0).unwrap() - 5.12).abs() < 1e-10);
        assert_eq!(skirt_depth(64.0, 20.0).unwrap(), 51.0);
        assert!(skirt_depth(0.0, 1.0).is_err());
    }

    #[test]
    fn flat_plane_is_two_triangles_with_zero_error() {
        let h = grid(9, |x, y| 12.0 + 2.0 * x - 3.0 * y);
        let (tris, surface, worst) = build(&h, 9, 0.0).unwrap();
        assert_eq!(tris.len(), 2);
        assert!(worst < 1e-10);
        assert!(surface.iter().zip(&h).all(|(a, b)| (a - b).abs() < 1e-10));
    }

    #[test]
    fn curved_surface_respects_requested_error() {
        let h = grid(17, |x, y| 0.4 * x * x + 0.2 * y * y + (x * y * 0.1).sin());
        let tolerance = 0.75;
        let (tris, _, worst) = build(&h, 17, tolerance).unwrap();
        assert!(tris.len() > 2);
        assert!(worst <= tolerance + 1e-9, "worst={worst}, tolerance={tolerance}");
    }

    #[test]
    fn zero_tolerance_never_exceeds_full_regular_lattice() {
        let h = grid(9, |x, y| (x * y).sin() + x * x);
        let (tris, _, worst) = build(&h, 9, 0.0).unwrap();
        assert!(tris.len() > 2);
        assert!(tris.len() <= 2 * 8 * 8);
        assert!(worst < 1e-9);
    }

    #[test]
    fn invalid_grid_and_nonfinite_samples_are_rejected() {
        assert!(build(&vec![0.0; 16], 4, 0.1).is_err());
        let mut h = vec![0.0; 81];
        h[7] = f64::NAN;
        assert!(build(&h, 9, 0.1).is_err());
    }
}


/// C ABI for the Python/ctypes map builder. The caller allocates the maximum regular
/// lattice capacity: 2*(n-1)^2 triangles, n*n surface samples. Triangle output is
/// packed as consecutive triples of u32 grid indices. Return codes: 0 success,
/// 1 invalid pointer/dimension/tolerance, 2 insufficient output capacity, 3 kernel error.
///
/// # Safety
/// All non-null pointers must reference buffers of the capacities supplied by the caller.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn earthng_far_rtin(
    n: usize,
    heights: *const f64,
    max_error: f64,
    triangles_out: *mut u32,
    triangle_capacity: usize,
    triangle_count_out: *mut usize,
    surface_out: *mut f64,
    surface_capacity: usize,
    worst_out: *mut f64,
) -> i32 {
    if n < 3 || n > 257 || heights.is_null() || triangles_out.is_null()
        || triangle_count_out.is_null() || surface_out.is_null() || worst_out.is_null()
    {
        return 1;
    }
    let Some(samples) = n.checked_mul(n) else { return 1 };
    let Some(max_triangles) = (n - 1).checked_mul(n - 1).and_then(|v| v.checked_mul(2)) else { return 1 };
    if surface_capacity < samples || triangle_capacity < max_triangles {
        return 2;
    }
    let input = unsafe { std::slice::from_raw_parts(heights, samples) };
    let (triangles, surface, worst) = match build(input, n, max_error) {
        Ok(value) => value,
        Err(_) => return 3,
    };
    unsafe {
        let out = std::slice::from_raw_parts_mut(triangles_out, max_triangles * 3);
        for (i, tri) in triangles.iter().enumerate() {
            out[i * 3..i * 3 + 3].copy_from_slice(tri);
        }
        std::slice::from_raw_parts_mut(surface_out, surface_capacity)[..samples].copy_from_slice(&surface);
        *triangle_count_out = triangles.len();
        *worst_out = worst;
    }
    0
}


#[cfg(test)]
mod ffi_tests {
    use super::earthng_far_rtin;

    #[test]
    fn ctypes_abi_writes_triangles_surface_and_error() {
        let n = 9usize;
        let heights: Vec<f64> = (0..n * n).map(|k| {
            let x = (k % n) as f64;
            let y = (k / n) as f64;
            5.0 + 2.0 * x - y
        }).collect();
        let capacity = 2 * (n - 1) * (n - 1);
        let mut triangles = vec![u32::MAX; capacity * 3];
        let mut surface = vec![f64::NAN; n * n];
        let mut count = usize::MAX;
        let mut worst = f64::NAN;
        let status = unsafe {
            earthng_far_rtin(n, heights.as_ptr(), 0.0, triangles.as_mut_ptr(), capacity,
                             &mut count, surface.as_mut_ptr(), surface.len(), &mut worst)
        };
        assert_eq!(status, 0);
        assert_eq!(count, 2);
        assert!(worst < 1e-10);
        assert!(surface.iter().zip(&heights).all(|(a, b)| (a - b).abs() < 1e-10));
        assert!(triangles[..count * 3].iter().all(|&i| i < (n * n) as u32));
    }

    #[test]
    #[test]
    fn ctypes_abi_exposes_normal_error_and_skirt_depth() {
        let reference = [10.0f64; 9];
        let model = [0.0f64; 9];
        let mut normal = 0.0;
        let status = unsafe {
            super::earthng_far_normal_error(3, reference.as_ptr(), model.as_ptr(), 1.0, &mut normal)
        };
        assert_eq!(status, 0);
        assert!((normal - 10.0).abs() < 1e-10);
        let mut depth = 0.0;
        let status = unsafe { super::earthng_far_skirt_depth(256.0, 0.0, &mut depth) };
        assert_eq!(status, 0);
        assert!((depth - 5.12).abs() < 1e-10);
    }

    fn ctypes_abi_rejects_short_output_buffers() {
        let n = 9usize;
        let heights = vec![0.0; n * n];
        let mut triangles = vec![0u32; 3];
        let mut surface = vec![0.0; n * n];
        let mut count = 0usize;
        let mut worst = 0.0;
        let status = unsafe {
            earthng_far_rtin(n, heights.as_ptr(), 0.0, triangles.as_mut_ptr(), 1,
                             &mut count, surface.as_mut_ptr(), surface.len(), &mut worst)
        };
        assert_eq!(status, 2);
    }
}


/// C ABI for normal-space LOD error. Returns 0 on success, 1 for invalid arguments.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn earthng_far_normal_error(
    n: usize, reference: *const f64, model: *const f64, spacing: f64, out: *mut f64,
) -> i32 {
    if n < 2 || n > 513 || reference.is_null() || model.is_null() || out.is_null() { return 1; }
    let Some(len) = n.checked_mul(n) else { return 1 };
    let reference = unsafe { std::slice::from_raw_parts(reference, len) };
    let model = unsafe { std::slice::from_raw_parts(model, len) };
    match normal_error(reference, model, n, spacing) {
        Ok(value) => { unsafe { *out = value; } 0 }
        Err(_) => 1,
    }
}

/// C ABI for the reference far-tile skirt depth. Returns 0 on success, 1 for invalid arguments.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn earthng_far_skirt_depth(size: f64, error: f64, out: *mut f64) -> i32 {
    if out.is_null() { return 1; }
    match skirt_depth(size, error) {
        Ok(value) => { unsafe { *out = value; } 0 }
        Err(_) => 1,
    }
}
