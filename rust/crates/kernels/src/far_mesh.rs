//! BeamNG.Earth far-local mesh assembly, adapted for EarthNG's offline pack builder.
//!
//! Produces indexed surface geometry, full-resolution shading normals, palette UVs,
//! planar tile UVs, measured geometric errors and boundary skirts.

use crate::far_rtin::{build as build_rtin, normal_error, skirt_depth, surface_at_split45};

const WATER_U: f64 = 0.02;

#[derive(Debug, Clone)]
pub struct FarLocalMesh {
    pub positions: Vec<[f64; 3]>,
    pub normals: Vec<[f64; 3]>,
    pub palette_uv: Vec<[f64; 2]>,
    pub planar_uv: Vec<[f64; 2]>,
    pub triangles: Vec<[u32; 3]>,
    pub surface: Vec<f64>,
    pub z_origin: f64,
    pub vertical_error: f64,
    pub normal_error: f64,
    pub skirt_depth: f64,
    pub sink: Option<f64>,
}

fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}

fn boundary_runs(n: usize) -> [Vec<usize>; 4] {
    let c = n - 1;
    [
        (0..n).collect(),
        (0..n).map(|y| y * n + c).collect(),
        (0..n).rev().map(|x| c * n + x).collect(),
        (0..n).rev().map(|y| y * n).collect(),
    ]
}



/// Expand RTIN triangles until every source-lattice sample along each tile edge
/// is an explicit mesh vertex. This gives neighbouring tiles a common boundary
/// chain even when their interior RTIN refinement differs.
fn boundary_chain(a: usize, b: usize, n: usize) -> Option<Vec<usize>> {
    let edge = n - 1;
    let (ax, ay) = (a % n, a / n);
    let (bx, by) = (b % n, b / n);
    if ay == by && (ay == 0 || ay == edge) {
        let step: isize = if bx >= ax { 1 } else { -1 };
        return Some((0..=((bx as isize - ax as isize).abs()))
            .map(|i| (ay * n) as isize + ax as isize + i * step)
            .map(|v| v as usize).collect());
    }
    if ax == bx && (ax == 0 || ax == edge) {
        let step: isize = if by >= ay { 1 } else { -1 };
        return Some((0..=((by as isize - ay as isize).abs()))
            .map(|i| (ay as isize + i * step) * n as isize + ax as isize)
            .map(|v| v as usize).collect());
    }
    None
}

fn constrain_boundary_edges(faces: Vec<[u32; 3]>, n: usize) -> Vec<[u32; 3]> {
    let mut pending = faces;
    let mut output = Vec::new();
    while let Some(face) = pending.pop() {
        let mut split = false;
        for edge in 0..3 {
            let start = face[edge] as usize;
            let end = face[(edge + 1) % 3] as usize;
            let opposite = face[(edge + 2) % 3];
            if let Some(chain) = boundary_chain(start, end, n) {
                if chain.len() > 2 {
                    for pair in chain.windows(2) {
                        pending.push([pair[0] as u32, pair[1] as u32, opposite]);
                    }
                    split = true;
                    break;
                }
            }
        }
        if !split {
            output.push(face);
        }
    }
    output
}

/// Build a complete local far tile. Heights and spacing are in metres.
/// reference is a (2*n-1) square high-resolution grid sampled at half spacing.
pub fn build(
    elev: &[f64], full: &[f64], reference: &[f64], n: usize,
    origin: [f64; 2], size: f64, spacing: f64, max_error: f64,
    quantum: Option<f64>, terrain: Option<(&[f64], usize, f64, f64)>,
) -> Result<FarLocalMesh, &'static str> {
    if n < 3 || n > 257 || !(n - 1).is_power_of_two()
        || elev.len() != n * n || full.len() != n * n
        || reference.len() != (2 * n - 1) * (2 * n - 1)
        || !size.is_finite() || size <= 0.0
        || !spacing.is_finite() || spacing <= 0.0
        || (size - spacing * (n - 1) as f64).abs() > size.max(1.0) * 1e-9
        || !origin[0].is_finite() || !origin[1].is_finite()
        || quantum.is_some_and(|q| !q.is_finite() || q <= 0.0)
        || terrain.is_some_and(|(t, tn, ts, margin)| tn < 2 || tn > 1025 || t.len() != tn * tn
            || !ts.is_finite() || ts <= 0.0 || !margin.is_finite() || t.iter().any(|v| !v.is_finite()))
        || elev.iter().chain(full).chain(reference).any(|v| !v.is_finite())
    { return Err("invalid far-local mesh dimensions or samples"); }

    let mut geometry = full.to_vec();
    if let Some(q) = quantum {
        for h in &mut geometry { *h = (*h / q).round_ties_even() * q; }
    }
    let (faces, mut surface, _) = build_rtin(&geometry, n, max_error)?;
    let faces = constrain_boundary_edges(faces, n);

    // Every perimeter lattice point is an explicit vertex after boundary
    // constraints are applied. Keep those vertices on the canonical source
    // surface, not on this tile's independently simplified RTIN plane. Without
    // this, neighbouring tiles can choose different boundary triangles and
    // disagree by as much as their individual RTIN error budgets.
    for i in 0..n {
        for k in [i, (n - 1) * n + i, i * n, i * n + (n - 1)] {
            surface[k] = geometry[k];
        }
    }

    let half = 2 * n - 1;
    let mut reference_model = Vec::with_capacity(half * half);
    let mut vertical_error = 0.0f64;
    for (k, &z) in reference.iter().enumerate() {
        let model = surface_at_split45(&surface, n, (k % half) as f64 * 0.5, (k / half) as f64 * 0.5)?;
        vertical_error = vertical_error.max((z - model).abs());
        reference_model.push(model);
    }
    let normal_error = normal_error(reference, &reference_model, half, spacing * 0.5)?;
    let skirt_depth = skirt_depth(size, vertical_error)?;
    let z_origin = (surface.iter().sum::<f64>() / surface.len() as f64).round_ties_even();

    let mut used = vec![false; n * n];
    for tri in &faces { for &idx in tri { used[idx as usize] = true; } }
    let mut remap = vec![u32::MAX; n * n];
    let mut positions = Vec::new();
    let mut normals = Vec::new();
    let mut palette_uv = Vec::new();
    let mut planar_uv = Vec::new();
    for k in 0..n * n {
        if !used[k] { continue; }
        let x = k % n;
        let y = k / n;
        remap[k] = positions.len() as u32;
        let x0 = x.saturating_sub(1);
        let x1 = (x + 1).min(n - 1);
        let y0 = y.saturating_sub(1);
        let y1 = (y + 1).min(n - 1);
        let dx_count = (x1 - x0) as f64;
        let dy_count = (y1 - y0) as f64;
        let dzdx = (geometry[y * n + x1] - geometry[y * n + x0]) / (dx_count * spacing);
        let dzdy = (geometry[y1 * n + x] - geometry[y0 * n + x]) / (dy_count * spacing);
        let raw = cross([spacing, 0.0, dzdx * spacing], [0.0, spacing, dzdy * spacing]);
        let length = (raw[0] * raw[0] + raw[1] * raw[1] + raw[2] * raw[2]).sqrt();
        if !length.is_finite() || length <= 0.0 { return Err("invalid far-local vertex normal"); }
        normals.push([raw[0] / length, raw[1] / length, raw[2] / length]);
        let slope_x = (elev[y * n + x1] - elev[y * n + x0]) / (dx_count * spacing);
        let slope_y = (elev[y1 * n + x] - elev[y0 * n + x]) / (dy_count * spacing);
        let slope = slope_x.hypot(slope_y).clamp(0.0, 1.0);
        let u = if elev[k] <= 0.5 && slope < 0.02 { WATER_U }
            else { 0.1 + 0.88 * (elev[k] / 5000.0).clamp(0.0, 1.0) };
        let v = 0.5 - 0.47 * slope;
        palette_uv.push([u, v]);
        let px = x as f64 * spacing;
        let py = y as f64 * spacing;
        positions.push([px, py, surface[k] - z_origin]);
        planar_uv.push([px / size, py / size]);
    }

    let mut triangles = Vec::with_capacity(faces.len() + 8 * (n - 1));
    for tri in faces {
        triangles.push([remap[tri[0] as usize], remap[tri[1] as usize], remap[tri[2] as usize]]);
    }
    for run in boundary_runs(n) {
        let mut previous: Option<(u32, u32)> = None;
        for source in run {
            let top = remap[source];
            if top == u32::MAX { continue; }
            let low = positions.len() as u32;
            let p = positions[top as usize];
            positions.push([p[0], p[1], p[2] - skirt_depth]);
            normals.push(normals[top as usize]);
            palette_uv.push(palette_uv[top as usize]);
            planar_uv.push(planar_uv[top as usize]);
            if let Some((last_top, last_low)) = previous {
                triangles.push([last_top, last_low, top]);
                triangles.push([top, last_low, low]);
            }
            previous = Some((top, low));
        }
    }
    let sink = if let Some((terrain_heights, tn, terrain_spacing, margin)) = terrain {
        let mut maximum = f64::NEG_INFINITY;
        for (k, &height) in terrain_heights.iter().enumerate() {
            let gx = (k % tn) as f64 * terrain_spacing / spacing;
            let gy = (k / tn) as f64 * terrain_spacing / spacing;
            let mesh_height = surface_at_split45(&surface, n, gx, gy)?;
            maximum = maximum.max(mesh_height - height);
        }
        Some(0.0f64.max(maximum) + margin)
    } else { None };
    Ok(FarLocalMesh { positions, normals, palette_uv, planar_uv, triangles, surface,
        z_origin, vertical_error, normal_error, skirt_depth, sink })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn grid(n: usize, f: impl Fn(f64, f64) -> f64) -> Vec<f64> {
        let mut v = Vec::with_capacity(n * n);
        for y in 0..n { for x in 0..n { v.push(f(x as f64, y as f64)); } }
        v
    }

    #[test]
    fn flat_tile_builds_surface_and_boundary_skirt() {
        let n = 9;
        let h = grid(n, |x, y| 100.0 + 2.0 * x + 3.0 * y);
        let reference = grid(2 * n - 1, |x, y| 100.0 + x + 1.5 * y);
        let mesh = build(&h, &h, &reference, n, [500.0, 700.0], 256.0, 32.0, 0.0, None, None).unwrap();
        let surface_vertices = mesh.positions.len() - 4 * n;
        assert!(surface_vertices >= 4 * (n - 1));
        assert!(mesh.triangles.len() >= 4 * (n - 1) + 8);
        assert!(mesh.vertical_error < 1e-8);
        assert!(mesh.normal_error < 1e-8);
        assert!((mesh.skirt_depth - 5.12).abs() < 1e-10);
        assert!(mesh.normals.iter().all(|n| n[2] > 0.0));
    }

    #[test]
    fn curved_tile_has_finite_geometry_and_attributes() {
        let n = 17;
        let h = grid(n, |x, y| 500.0 + 0.7 * x * x + 0.3 * y * y + (x * y * 0.1).sin());
        let reference = grid(2 * n - 1, |x, y| 500.0 + 0.175 * x * x + 0.075 * y * y + (x * y * 0.025).sin());
        let mesh = build(&h, &h, &reference, n, [0.0, 0.0], 512.0, 32.0, 0.5, None, None).unwrap();
        assert!(mesh.triangles.len() > 2);
        assert!(mesh.vertical_error.is_finite() && mesh.normal_error.is_finite());
        assert!(mesh.positions.iter().flatten().all(|v| v.is_finite()));
        assert_eq!(mesh.positions.len(), mesh.normals.len());
        assert_eq!(mesh.positions.len(), mesh.palette_uv.len());
        assert_eq!(mesh.positions.len(), mesh.planar_uv.len());
    }

    #[test]
    fn quantisation_and_terrain_sink_follow_near_tile_contract() {
        let n = 9;
        let elev = grid(n, |x, y| 100.0 + 2.0*x + 3.0*y);
        let full = grid(n, |x, y| 100.3 + 2.0*x + 3.0*y);
        let reference = grid(2*n-1, |x, y| 100.3 + x + 1.5*y);
        let terrain = grid(n, |x, y| 98.0 + 2.0*x + 3.0*y);
        let mesh = build(&elev, &full, &reference, n, [0.0, 0.0], 256.0, 32.0, 0.0,
                         Some(0.5), Some((&terrain, n, 32.0, 0.5))).unwrap();
        assert_eq!(mesh.sink, Some(3.0));
        assert!(mesh.surface.iter().all(|z| (*z * 2.0 - (*z * 2.0).round()).abs() < 1e-10));
    }

    #[test]
    fn shared_boundary_uses_source_heights_independent_of_interior_lod() {
        let n = 17usize;
        let shared = |y: f64| 80.0 + 0.4 * y + 2.0 * (y * 0.3).sin();
        let a = grid(n, |x, y| if x == (n - 1) as f64 { shared(y) }
                             else { shared(y) + 8.0 * (x * 0.4).sin() });
        let b = grid(n, |x, y| if x == 0.0 { shared(y) }
                             else { shared(y) - 11.0 * (x * 0.35).cos() });
        let half = 2 * n - 1;
        let reference_a = grid(half, |x, y| 80.0 + 0.2 * y + 2.0 * (y * 0.15).sin());
        let reference_b = reference_a.clone();
        let left = build(&a, &a, &reference_a, n, [0.0, 0.0], 512.0, 32.0,
                         4.0, None, None).unwrap();
        let right = build(&b, &b, &reference_b, n, [512.0, 0.0], 512.0, 32.0,
                          4.0, None, None).unwrap();
        for y in 0..n {
            let expected = shared(y as f64);
            assert!((left.surface[y * n + (n - 1)] - expected).abs() < 1e-10);
            assert!((right.surface[y * n] - expected).abs() < 1e-10);
            assert!((left.surface[y * n + (n - 1)] - right.surface[y * n]).abs() < 1e-10);
        }
    }

    #[test]
    fn rejects_inconsistent_reference_grid() {
        let h = vec![0.0; 81];
        assert!(build(&h, &h, &h, 9, [0.0, 0.0], 256.0, 32.0, 1.0, None, None).is_err());
    }



    #[test]
    fn every_boundary_lattice_sample_is_explicit_and_edges_are_segmented() {
        let n = 9usize;
        let flat = vec![0.0; n * n];
        let half = 2 * n - 1;
        let reference = vec![0.0; half * half];
        let mesh = build(&flat, &flat, &reference, n, [0.0, 0.0], 256.0, 32.0,
                         0.0, None, None).unwrap();
        let surface_count = mesh.positions.len() - 4 * n;
        for i in 0..n {
            for (x, y) in [(i, 0), (n - 1, i), (n - 1 - i, n - 1), (0, n - 1 - i)] {
                assert!(mesh.positions[..surface_count].iter().any(|p|
                    (p[0] - x as f64 * 32.0).abs() < 1e-9 &&
                    (p[1] - y as f64 * 32.0).abs() < 1e-9));
            }
        }
        for i in 0..(n - 1) {
            let segments = [
                ([i as f64 * 32.0, 0.0], [(i + 1) as f64 * 32.0, 0.0]),
                ([256.0, i as f64 * 32.0], [256.0, (i + 1) as f64 * 32.0]),
                ([(n - 1 - i) as f64 * 32.0, 256.0], [(n - 2 - i) as f64 * 32.0, 256.0]),
                ([0.0, (n - 1 - i) as f64 * 32.0], [0.0, (n - 2 - i) as f64 * 32.0]),
            ];
            for (a, b) in segments {
                assert!(mesh.triangles.iter().any(|tri| {
                    let points = [mesh.positions[tri[0] as usize], mesh.positions[tri[1] as usize],
                                  mesh.positions[tri[2] as usize]];
                    (0..3).any(|e| {
                        let p = points[e]; let q = points[(e + 1) % 3];
                        ((p[0]-a[0]).abs()<1e-9 && (p[1]-a[1]).abs()<1e-9 &&
                         (q[0]-b[0]).abs()<1e-9 && (q[1]-b[1]).abs()<1e-9) ||
                        ((q[0]-a[0]).abs()<1e-9 && (q[1]-a[1]).abs()<1e-9 &&
                         (p[0]-b[0]).abs()<1e-9 && (p[1]-b[1]).abs()<1e-9)
                    })
                }), "missing constrained boundary segment");
            }
        }
    }
}


/// C ABI for the complete far-local tile mesh. Output buffers are flat arrays:
/// positions/normals (3 * vertex_capacity), UVs (2 * vertex_capacity),
/// triangles (3 * triangle_capacity), surface (n*n). Returns 0 on success,
/// 1 invalid input, 2 insufficient capacity, 3 mesh construction error.
///
/// # Safety
/// Every non-null pointer must reference a writable buffer of its declared capacity.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn earthng_far_local_mesh(
    n: usize, elev: *const f64, full: *const f64, reference: *const f64,
    origin_x: f64, origin_y: f64, size: f64, spacing: f64, max_error: f64, quantum: f64,
    terrain: *const f64, terrain_n: usize, terrain_spacing: f64, margin: f64,
    positions_out: *mut f64, normals_out: *mut f64, palette_uv_out: *mut f64,
    planar_uv_out: *mut f64, triangles_out: *mut u32, surface_out: *mut f64,
    vertex_capacity: usize, triangle_capacity: usize,
    vertex_count_out: *mut usize, triangle_count_out: *mut usize,
    z_origin_out: *mut f64, vertical_error_out: *mut f64,
    normal_error_out: *mut f64, skirt_depth_out: *mut f64, sink_out: *mut f64,
) -> i32 {
    if n < 3 || n > 257 || elev.is_null() || full.is_null() || reference.is_null()
        || positions_out.is_null() || normals_out.is_null() || palette_uv_out.is_null()
        || planar_uv_out.is_null() || triangles_out.is_null() || surface_out.is_null()
        || vertex_count_out.is_null() || triangle_count_out.is_null() || z_origin_out.is_null()
        || vertical_error_out.is_null() || normal_error_out.is_null() || skirt_depth_out.is_null() || sink_out.is_null()
        || terrain_n > 1025 || (terrain_n > 0 && terrain.is_null())
    { return 1; }
    let Some(samples) = n.checked_mul(n) else { return 1 };
    let Some(half) = n.checked_mul(2).and_then(|v| v.checked_sub(1)) else { return 1 };
    let Some(reference_len) = half.checked_mul(half) else { return 1 };
    let Some(max_vertices) = samples.checked_add(4 * n) else { return 1 };
    let Some(max_triangles) = (n - 1).checked_mul(n - 1).and_then(|v| v.checked_mul(2))
        .and_then(|v| v.checked_add(12 * (n - 1))) else { return 1 };
    if vertex_capacity < max_vertices || triangle_capacity < max_triangles { return 2; }
    let elev = unsafe { std::slice::from_raw_parts(elev, samples) };
    let full = unsafe { std::slice::from_raw_parts(full, samples) };
    let reference = unsafe { std::slice::from_raw_parts(reference, reference_len) };
    let Some(terrain_samples) = terrain_n.checked_mul(terrain_n) else { return 1 };
    let terrain_data = if terrain_n > 0 { Some(unsafe { std::slice::from_raw_parts(terrain, terrain_samples) }) } else { None };
    let terrain_args = terrain_data.map(|t| (t, terrain_n, terrain_spacing, margin));
    let quantum_arg = if quantum == 0.0 { None } else { Some(quantum) };
    let mesh = match build(elev, full, reference, n, [origin_x, origin_y], size, spacing, max_error, quantum_arg, terrain_args) {
        Ok(mesh) => mesh,
        Err(_) => return 3,
    };
    unsafe {
        let vertices = mesh.positions.len();
        let triangles = mesh.triangles.len();
        let p = std::slice::from_raw_parts_mut(positions_out, max_vertices * 3);
        let no = std::slice::from_raw_parts_mut(normals_out, max_vertices * 3);
        let uv = std::slice::from_raw_parts_mut(palette_uv_out, max_vertices * 2);
        let planar = std::slice::from_raw_parts_mut(planar_uv_out, max_vertices * 2);
        let tri = std::slice::from_raw_parts_mut(triangles_out, max_triangles * 3);
        for i in 0..vertices {
            p[i*3..i*3+3].copy_from_slice(&mesh.positions[i]);
            no[i*3..i*3+3].copy_from_slice(&mesh.normals[i]);
            uv[i*2..i*2+2].copy_from_slice(&mesh.palette_uv[i]);
            planar[i*2..i*2+2].copy_from_slice(&mesh.planar_uv[i]);
        }
        for i in 0..triangles { tri[i*3..i*3+3].copy_from_slice(&mesh.triangles[i]); }
        std::slice::from_raw_parts_mut(surface_out, samples).copy_from_slice(&mesh.surface);
        *vertex_count_out = vertices;
        *triangle_count_out = triangles;
        *z_origin_out = mesh.z_origin;
        *vertical_error_out = mesh.vertical_error;
        *normal_error_out = mesh.normal_error;
        *skirt_depth_out = mesh.skirt_depth;
        *sink_out = mesh.sink.unwrap_or(f64::NAN);
    }
    0
}

#[cfg(test)]
mod ffi_tests {
    use super::earthng_far_local_mesh;

    #[test]
    fn ctypes_abi_writes_complete_tile_mesh() {
        let n = 9usize;
        let elev: Vec<f64> = (0..n*n).map(|k| 100.0 + 2.0*(k%n) as f64 + 3.0*(k/n) as f64).collect();
        let full = elev.clone();
        let half = 2*n-1;
        let reference: Vec<f64> = (0..half*half).map(|k| 100.0 + (k%half) as f64 + 1.5*(k/half) as f64).collect();
        let vc = n*n + 4*n;
        let tc = 2*(n-1)*(n-1) + 12*(n-1);
        let mut positions = vec![0.0; vc*3];
        let mut normals = vec![0.0; vc*3];
        let mut palette = vec![0.0; vc*2];
        let mut planar = vec![0.0; vc*2];
        let mut triangles = vec![0u32; tc*3];
        let mut surface = vec![0.0; n*n];
        let (mut nv, mut nt) = (0usize, 0usize);
        let (mut pz, mut ev, mut en, mut skirt, mut sink) = (0.0, 0.0, 0.0, 0.0, 0.0);
        let status = unsafe {
            earthng_far_local_mesh(
                n, elev.as_ptr(), full.as_ptr(), reference.as_ptr(),
                0.0, 0.0, 256.0, 32.0, 0.0, 0.0,
                std::ptr::null(), 0, 2.0, 0.5,
                positions.as_mut_ptr(), normals.as_mut_ptr(), palette.as_mut_ptr(),
                planar.as_mut_ptr(), triangles.as_mut_ptr(), surface.as_mut_ptr(),
                vc, tc, &mut nv, &mut nt, &mut pz, &mut ev, &mut en, &mut skirt, &mut sink,
            )
        };
        assert_eq!(status, 0);
        assert!(nv >= 4 * (n - 1) + 4);
        assert!(nt >= 4 * (n - 1) + 8);
        assert!(ev < 1e-8 && en < 1e-8);
        assert!((skirt - 5.12).abs() < 1e-10);
        assert!(triangles[..nt*3].iter().all(|&i| (i as usize) < nv));
    }
}
