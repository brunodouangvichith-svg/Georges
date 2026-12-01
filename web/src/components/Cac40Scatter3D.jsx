import { useEffect, useMemo, useRef, useState } from "react";
import { buildPoints, pickPoint, project } from "./scatter3dLayout";
import { nf, signed } from "../lib/format";

// Nuage de points 3D des valeurs du CAC 40 (prototype). Dessiné sur un <canvas>
// 2D, comme le tore de l'Univers. Aucune donnée n'est calculée ici : chaque bille
// est une ligne du tableau (confiance, variation 5 séances, secteur). Le canvas
// n'est pas lisible au clavier ni au lecteur d'écran : le tableau en est
// l'équivalent accessible (bascule « Tableau / 3D »).

const W = 900;
const H = 520;
const DEFAULT_VIEW = { yaw: -0.6, pitch: 0.35 };
const DECISION_VAR = { achat: "--positive", surveiller: "--warning", alleger: "--negative" };

const decisionKey = (d) => (d === "Achat" || d === "Renforcer" ? "achat" : d === "Surveiller" ? "surveiller" : d == null ? null : "alleger");
const cssVar = (name, fallback) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;

const CUBE = [-1, 1].flatMap((x) => [-1, 1].flatMap((y) => [-1, 1].map((z) => ({ x, y, z }))));
const EDGES = CUBE.flatMap((a, i) => CUBE.slice(i + 1).filter((b) => [a.x !== b.x, a.y !== b.y, a.z !== b.z].filter(Boolean).length === 1).map((b) => [a, b]));

function draw(ctx, { points, view, hovered, ratio }) {
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, W, H);
  const dim = cssVar("--text-dim", "#8b96b8");
  const hair = cssVar("--hairline", "#2b3660");
  const colors = {
    achat: cssVar("--positive", "#2fbf82"),
    surveiller: cssVar("--warning", "#e3a344"),
    alleger: cssVar("--negative", "#e2555f"),
    none: dim,
  };
  ctx.lineWidth = 1;
  ctx.strokeStyle = hair;
  for (const [a, b] of EDGES) {
    const pa = project(a, view, W, H);
    const pb = project(b, view, W, H);
    ctx.beginPath();
    ctx.moveTo(pa.sx, pa.sy);
    ctx.lineTo(pb.sx, pb.sy);
    ctx.stroke();
  }
  // Légende des axes, posée au bout de chacun.
  ctx.fillStyle = dim;
  ctx.font = "12px sans-serif";
  const label = (p, text) => {
    const { sx, sy } = project(p, view, W, H);
    ctx.fillText(text, sx + 6, sy - 6);
  };
  label({ x: 1, y: -1, z: -1 }, "5 séances →");
  label({ x: -1, y: 1, z: -1 }, "Confiance ↑");
  label({ x: -1, y: -1, z: 1 }, "Secteur (A→Z)");

  const ordered = points.map((p) => ({ p, ...project(p, view, W, H) })).sort((a, b) => a.depth - b.depth);
  for (const { p, sx, sy, scale } of ordered) {
    const key = decisionKey(p.row.decision_type) ?? "none";
    ctx.beginPath();
    ctx.arc(sx, sy, 6 * scale, 0, Math.PI * 2);
    ctx.fillStyle = colors[key];
    ctx.globalAlpha = hovered && hovered !== p ? 0.35 : 0.9;
    ctx.fill();
    ctx.globalAlpha = 1;
    if (hovered === p) {
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#fff";
      ctx.stroke();
      ctx.fillStyle = "#fff";
      ctx.font = "13px sans-serif";
      ctx.fillText(p.row.name, sx + 10, sy - 10);
    }
  }
}

export default function Cac40Scatter3D({ rows }) {
  const canvasRef = useRef(null);
  const drag = useRef(null);
  const [view, setView] = useState(DEFAULT_VIEW);
  const [hovered, setHovered] = useState(null);
  const { points, skipped } = useMemo(() => buildPoints(rows), [rows]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext?.("2d");
    if (!ctx) return;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(W * ratio);
    canvas.height = Math.round(H * ratio);
    draw(ctx, { points, view, hovered, ratio });
  }, [points, view, hovered]);

  const local = (e) => {
    const r = e.currentTarget.getBoundingClientRect();
    return [((e.clientX - r.left) / r.width) * W, ((e.clientY - r.top) / r.height) * H];
  };
  const onDown = (e) => {
    e.currentTarget.setPointerCapture?.(e.pointerId);
    drag.current = { x: e.clientX, y: e.clientY };
  };
  const onMove = (e) => {
    if (drag.current) {
      const dx = e.clientX - drag.current.x;
      const dy = e.clientY - drag.current.y;
      drag.current = { x: e.clientX, y: e.clientY };
      setView((v) => ({ yaw: v.yaw + dx * 0.008, pitch: Math.max(-1.4, Math.min(1.4, v.pitch + dy * 0.008)) }));
      return;
    }
    const [px, py] = local(e);
    setHovered(pickPoint(points, view, W, H, px, py));
  };
  const endDrag = () => {
    drag.current = null;
  };

  const r = hovered?.row;
  return (
    <div className="flex flex-col gap-2">
      <canvas
        ref={canvasRef}
        role="img"
        aria-label="Nuage de points 3D des valeurs du CAC 40 : confiance, variation sur 5 séances et secteur. Utilise le bouton Tableau pour la version lisible au clavier."
        className="w-full rounded-lg touch-none cursor-grab"
        style={{ aspectRatio: `${W} / ${H}`, background: "var(--bg)", border: "1px solid var(--hairline)" }}
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
        onPointerLeave={() => setHovered(null)}
      />
      <div className="flex flex-wrap items-center gap-3 text-[12px]" style={{ color: "var(--text-dim)" }}>
        <span role="status">
          {r ? `${r.name} · ${r.decision_type ?? "sans décision"} · confiance ${nf(r.confidence, 0)} % · ${signed(r.week_change_pct)} · ${r.sector ?? "—"}` : "Survole une bille pour voir la valeur. Glisse pour tourner."}
        </span>
        <button type="button" className="gd-btn ml-auto" onClick={() => setView(DEFAULT_VIEW)}>
          Réinitialiser la vue
        </button>
      </div>
      <div className="flex flex-wrap gap-3 text-[12px]" style={{ color: "var(--text-dim)" }}>
        {Object.entries({ Achat: "achat", Surveiller: "surveiller", Alléger: "alleger" }).map(([label, k]) => (
          <span key={k} className="inline-flex items-center gap-1.5">
            <span aria-hidden="true" className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: `var(${DECISION_VAR[k]})` }} />
            {label}
          </span>
        ))}
        {skipped > 0 && <span>{skipped} valeur(s) sans confiance ou variation, non affichée(s)</span>}
      </div>
    </div>
  );
}
