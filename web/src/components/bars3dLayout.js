// Géométrie des barres 3D du tableau Trading (voir Cac40Bars3D.jsx), séparée du
// composant pour être testée seule. Même principe que le tore de l'Univers :
// projection en perspective calculée à la main, sans bibliothèque 3D.

export const CAMERA = 3.4; // distance de la caméra (scène dans un cube de côté 2)
const ZONE_GAP = 1; // cases vides entre deux zones de secteur
const FILL = 0.7; // part de la case occupée par la colonne
const MIN_HEIGHT = 0.03; // une confiance de 0 reste visible

const sectorFamily = (sector) => (sector || "Autre").split(" / ")[0].trim() || "Autre";

// Une zone par famille de secteur (la partie avant " / "), rangées en grille ;
// dans une zone, une colonne par valeur. Hauteur = confiance (0-100). Une valeur
// sans confiance ne peut pas être dessinée : elle est comptée dans `skipped`,
// jamais posée avec une hauteur inventée.
export function buildBars(rows) {
  const usable = rows.filter((r) => Number.isFinite(r.confidence));
  const byFamily = new Map();
  for (const r of usable) {
    const f = sectorFamily(r.sector);
    if (!byFamily.has(f)) byFamily.set(f, []);
    byFamily.get(f).push(r);
  }
  const families = [...byFamily.keys()].sort((a, b) => a.localeCompare(b, "fr"));
  const perRow = Math.max(1, Math.ceil(Math.sqrt(families.length)));
  const side = Math.max(1, Math.ceil(Math.sqrt(Math.max(1, ...[...byFamily.values()].map((l) => l.length)))));
  const cells = perRow * side + (perRow - 1) * ZONE_GAP;
  const pitch = 2 / cells;
  const bars = [];
  const zones = [];
  families.forEach((family, fi) => {
    const zx = (fi % perRow) * (side + ZONE_GAP);
    const zz = Math.floor(fi / perRow) * (side + ZONE_GAP);
    zones.push({ family, x0: -1 + zx * pitch, x1: -1 + (zx + side) * pitch, z0: -1 + zz * pitch, z1: -1 + (zz + side) * pitch });
    byFamily
      .get(family)
      .slice()
      .sort((a, b) => b.confidence - a.confidence)
      .forEach((row, i) => {
        const gx = zx + (i % side);
        const gz = zz + Math.floor(i / side);
        bars.push({
          row,
          family,
          cx: -1 + (gx + 0.5) * pitch,
          cz: -1 + (gz + 0.5) * pitch,
          half: (pitch * FILL) / 2,
          y0: -1,
          y1: -1 + Math.max(MIN_HEIGHT, (Math.min(100, Math.max(0, row.confidence)) / 100) * 2),
        });
      });
  });
  return { bars, zones, skipped: rows.length - usable.length };
}

// Rotation autour de Y (yaw) puis de X (pitch).
export function rotate(p, { yaw, pitch }) {
  const x1 = p.x * Math.cos(yaw) + p.z * Math.sin(yaw);
  const z1 = -p.x * Math.sin(yaw) + p.z * Math.cos(yaw);
  return { x: x1, y: p.y * Math.cos(pitch) - z1 * Math.sin(pitch), z: p.y * Math.sin(pitch) + z1 * Math.cos(pitch) };
}

export function project(p, view, width, height) {
  const r = rotate(p, view);
  const scale = CAMERA / (CAMERA - r.z);
  const unit = Math.min(width, height) * 0.36;
  return { sx: width / 2 + r.x * scale * unit, sy: height / 2 - r.y * scale * unit, scale, depth: r.z };
}

// Les 6 faces d'une colonne : coins (indices dans corners()) et normale sortante.
const FACES = [
  { idx: [0, 1, 2, 3], n: { x: 0, y: -1, z: 0 }, shade: 0.5 }, // dessous
  { idx: [4, 5, 6, 7], n: { x: 0, y: 1, z: 0 }, shade: 0 }, // dessus
  { idx: [0, 1, 5, 4], n: { x: 0, y: 0, z: -1 }, shade: 0.35 },
  { idx: [3, 2, 6, 7], n: { x: 0, y: 0, z: 1 }, shade: 0.35 },
  { idx: [0, 3, 7, 4], n: { x: -1, y: 0, z: 0 }, shade: 0.2 },
  { idx: [1, 2, 6, 5], n: { x: 1, y: 0, z: 0 }, shade: 0.2 },
];

export function corners(b) {
  const { cx, cz, half, y0, y1 } = b;
  return [
    { x: cx - half, y: y0, z: cz - half },
    { x: cx + half, y: y0, z: cz - half },
    { x: cx + half, y: y0, z: cz + half },
    { x: cx - half, y: y0, z: cz + half },
    { x: cx - half, y: y1, z: cz - half },
    { x: cx + half, y: y1, z: cz - half },
    { x: cx + half, y: y1, z: cz + half },
    { x: cx - half, y: y1, z: cz + half },
  ];
}

// Faces visibles d'une colonne depuis la caméra (placée en z = CAMERA après rotation),
// avec leur polygone écran et leur assombrissement.
export function visibleFaces(b, view, width, height) {
  const pts = corners(b);
  const proj = pts.map((p) => project(p, view, width, height));
  const rot = pts.map((p) => rotate(p, view));
  const out = [];
  for (const f of FACES) {
    const n = rotate(f.n, view);
    const c = f.idx.reduce((a, i) => ({ x: a.x + rot[i].x / 4, y: a.y + rot[i].y / 4, z: a.z + rot[i].z / 4 }), { x: 0, y: 0, z: 0 });
    if (n.x * (0 - c.x) + n.y * (0 - c.y) + n.z * (CAMERA - c.z) <= 0) continue;
    out.push({ poly: f.idx.map((i) => [proj[i].sx, proj[i].sy]), shade: f.shade });
  }
  return out;
}

export const barDepth = (b, view) => rotate({ x: b.cx, y: (b.y0 + b.y1) / 2, z: b.cz }, view).z;

// La colonne la plus proche du curseur (sommet ou milieu), à `tolerance` pixels près.
export function pickBar(bars, view, width, height, px, py, tolerance = 14) {
  let best = null;
  for (const b of bars) {
    const depth = barDepth(b, view);
    for (const y of [b.y1, (b.y0 + b.y1) / 2]) {
      const { sx, sy, scale } = project({ x: b.cx, y, z: b.cz }, view, width, height);
      const d = Math.hypot(sx - px, sy - py);
      if (d <= tolerance * Math.max(1, scale) && (!best || d < best.d - 0.5 || (Math.abs(d - best.d) <= 0.5 && depth > best.depth))) best = { b, d, depth };
    }
  }
  return best?.b ?? null;
}
