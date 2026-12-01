// Géométrie du nuage de points 3D du tableau Trading (voir Cac40Scatter3D.jsx),
// séparée du composant pour être testée seule. Même principe que le tore de
// l'Univers : projection en perspective calculée à la main, sans bibliothèque 3D.

export const CAMERA = 3.4; // distance de la caméra (cube de côté 2 centré sur l'origine)

const sectorFamily = (sector) => (sector || "Autre").split(" / ")[0].trim() || "Autre";

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// x = variation sur 5 séances, y = confiance (0-100), z = famille de secteur.
// Une valeur sans confiance ou sans variation ne peut pas être placée : elle est
// comptée dans `skipped`, jamais posée à une position inventée.
export function buildPoints(rows) {
  const usable = rows.filter((r) => Number.isFinite(r.confidence) && Number.isFinite(r.week_change_pct));
  const families = [...new Set(usable.map((r) => sectorFamily(r.sector)))].sort((a, b) => a.localeCompare(b, "fr"));
  const maxMove = Math.max(1, ...usable.map((r) => Math.abs(r.week_change_pct)));
  const points = usable.map((r) => {
    const family = sectorFamily(r.sector);
    const fi = families.indexOf(family);
    return {
      row: r,
      family,
      x: clamp(r.week_change_pct / maxMove, -1, 1),
      y: clamp(r.confidence / 50 - 1, -1, 1),
      z: families.length > 1 ? (fi / (families.length - 1)) * 2 - 1 : 0,
    };
  });
  return { points, families, maxMove, skipped: rows.length - usable.length };
}

// Rotation autour de Y (yaw) puis de X (pitch), puis perspective.
export function project(p, { yaw, pitch }, width, height) {
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const x1 = p.x * cy + p.z * sy;
  const z1 = -p.x * sy + p.z * cy;
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);
  const y2 = p.y * cp - z1 * sp;
  const z2 = p.y * sp + z1 * cp;
  const scale = CAMERA / (CAMERA - z2);
  const unit = Math.min(width, height) * 0.36;
  return { sx: width / 2 + x1 * scale * unit, sy: height / 2 - y2 * scale * unit, scale, depth: z2 };
}

// Le point le plus proche du curseur, à `tolerance` pixels près (celui de devant si égalité).
export function pickPoint(points, view, width, height, px, py, tolerance = 14) {
  let best = null;
  for (const p of points) {
    const { sx, sy, scale, depth } = project(p, view, width, height);
    const d = Math.hypot(sx - px, sy - py);
    if (d <= tolerance * Math.max(1, scale) && (!best || d < best.d - 0.5 || (Math.abs(d - best.d) <= 0.5 && depth > best.depth))) {
      best = { p, d, depth };
    }
  }
  return best?.p ?? null;
}
