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
}

fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}

fn boundary(n: usize) -> Vec<usize> {
    let c = n - 1;
    let mut out = Vec::with_capacity(4 * c);
    for x in 0..=c { out.push(x); }
    for y in 1..=c { out.push(y * n + c); }
    for x in (0..c).rev() { out.push(c * n + x); }
    for y in (1..c).rev() { out.push(y * n); }
    out
}

/// Build a complete local far tile. Heights and spacing are in metres.
/// reference is a (2*n-1) square high-resolution grid sampled at half spacing.
pub fn build(
    elev: &[f64], full: &[f64], reference: &[f64], n: usize,
    origin: [f64; 2], size: f64, spacing: f64, max_error: f64,
) -> Result<FarLocalMesh, &'static str> {
    if n < 3 || n > 257 || !(n - 1).is_power_of_two()
        || elev.len() != n * n || full.len() != n * n
        || reference.len() != (2 * n - 1) * (2 * n - 1)
        || !size.is_finite() || size <= 0.0
        || !spacing.is_finite() || spacing <= 0.0
        || !origin[0].is_finite() || !origin[1].is_finite()
        || elev.iter().chain(full).chain(reference).any(|v| !v.is_finite())
    { return Err("invalid far-local mesh dimensions or samples"); }

    let (faces, surface, _) = build_rtin(full, n, max_error)?;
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
    let z_origin = surface.iter().sum::<f64>() / surface.len() as f64;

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
        let dzdx = (full[y * n + x1] - full[y * n + x0]) / (dx_count * spacing);
        let dzdy = (full[y1 * n + x] - full[y0 * n + x]) / (dy_count * spacing);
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
    let mut previous: Option<(u32, u32)> = None;
    for source in boundary(n) {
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
    Ok(FarLocalMesh { positions, normals, palette_uv, planar_uv, triangles, surface,
        z_origin, vertical_error, normal_error, skirt_depth })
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
        let mesh = build(&h, &h, &reference, n, [500.0, 700.0], 256.0, 32.0, 0.0).unwrap();
        assert_eq!(mesh.triangles.len(), 2 + 2 * 4 * (n - 1) - 2);
        assert_eq!(mesh.positions.len(), n * n + 4 * (n - 1));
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
        let mesh = build(&h, &h, &reference, n, [0.0, 0.0], 512.0, 32.0, 0.5).unwrap();
        assert!(mesh.triangles.len() > 2);
        assert!(mesh.vertical_error.is_finite() && mesh.normal_error.is_finite());
        assert!(mesh.positions.iter().flatten().all(|v| v.is_finite()));
        assert_eq!(mesh.positions.len(), mesh.normals.len());
        assert_eq!(mesh.positions.len(), mesh.palette_uv.len());
        assert_eq!(mesh.positions.len(), mesh.planar_uv.len());
    }

    #[test]
    fn rejects_inconsistent_reference_grid() {
        let h = vec![0.0; 81];
        assert!(build(&h, &h, &h, 9, [0.0, 0.0], 256.0, 32.0, 1.0).is_err());
    }
}
