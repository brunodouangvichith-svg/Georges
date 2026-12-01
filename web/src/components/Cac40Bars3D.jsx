import { useEffect, useMemo, useRef, useState } from "react";
import { barDepth, buildBars, pickBar, project, visibleFaces } from "./bars3dLayout";
import { nf, signed } from "../lib/format";

// Barres 3D des valeurs du CAC 40 (prototype) : une zone par secteur, une colonne
// par valeur, hauteur = confiance, couleur = décision. Dessiné sur un <canvas>
// 2D, comme le tore de l'Univers. Aucune donnée n'est calculée ici : chaque
// colonne est une ligne du tableau. Le canvas n'est pas lisible au clavier ni au
// lecteur d'écran : le tableau en est l'équivalent accessible (bascule « Tableau / 3D »).

const W = 900;
const H = 520;
const DEFAULT_VIEW = { yaw: -0.7, pitch: 0.55 };
const DECISION_VAR = { achat: "--positive", surveiller: "--warning", alleger: "--negative" };

const decisionKey = (d) => (d === "Achat" || d === "Renforcer" ? "achat" : d === "Surveiller" ? "surveiller" : d == null ? "none" : "alleger");
const cssVar = (name, fallback) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;

function draw(ctx, { bars, zones, view, hovered, ratio }) {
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
  // Sols des zones + nom du secteur.
  ctx.font = "12px sans-serif";
  for (const z of zones) {
    const poly = [
      { x: z.x0, y: -1, z: z.z0 },
      { x: z.x1, y: -1, z: z.z0 },
      { x: z.x1, y: -1, z: z.z1 },
      { x: z.x0, y: -1, z: z.z1 },
    ].map((p) => project(p, view, W, H));
    ctx.beginPath();
    poly.forEach((p, i) => (i ? ctx.lineTo(p.sx, p.sy) : ctx.moveTo(p.sx, p.sy)));
    ctx.closePath();
    ctx.globalAlpha = 0.35;
    ctx.fillStyle = hair;
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.strokeStyle = hair;
    ctx.stroke();
    const l = project({ x: (z.x0 + z.x1) / 2, y: -1, z: z.z1 }, view, W, H);
    ctx.fillStyle = dim;
    ctx.textAlign = "center";
    ctx.fillText(z.family, l.sx, l.sy + 16);
  }
  ctx.textAlign = "start";
  // Colonnes, de la plus loin à la plus proche.
  const ordered = [...bars].sort((a, b) => barDepth(a, view) - barDepth(b, view));
  for (const b of ordered) {
    const color = colors[decisionKey(b.row.decision_type)];
    const dimmed = hovered && hovered !== b;
    for (const f of visibleFaces(b, view, W, H)) {
      ctx.beginPath();
      f.poly.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.closePath();
      ctx.globalAlpha = dimmed ? 0.35 : 1;
      ctx.fillStyle = color;
      ctx.fill();
      if (f.shade) {
        ctx.fillStyle = `rgba(0,0,0,${f.shade})`;
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (hovered === b) {
        ctx.lineWidth = 2;
        ctx.strokeStyle = "#fff";
        ctx.stroke();
        ctx.lineWidth = 1;
      }
    }
    if (hovered === b) {
      const t = project({ x: b.cx, y: b.y1, z: b.cz }, view, W, H);
      ctx.fillStyle = "#fff";
      ctx.font = "13px sans-serif";
      ctx.fillText(b.row.name, t.sx + 8, t.sy - 8);
      ctx.font = "12px sans-serif";
    }
  }
}

export default function Cac40Bars3D({ rows }) {
  const canvasRef = useRef(null);
  const drag = useRef(null);
  const [view, setView] = useState(DEFAULT_VIEW);
  const [hovered, setHovered] = useState(null);
  const { bars, zones, skipped } = useMemo(() => buildBars(rows), [rows]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext?.("2d");
    if (!ctx) return;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(W * ratio);
    canvas.height = Math.round(H * ratio);
    draw(ctx, { bars, zones, view, hovered, ratio });
  }, [bars, zones, view, hovered]);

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
      setView((v) => ({ yaw: v.yaw + dx * 0.008, pitch: Math.max(0.05, Math.min(1.4, v.pitch + dy * 0.008)) }));
      return;
    }
    const [px, py] = local(e);
    setHovered(pickBar(bars, view, W, H, px, py));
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
        aria-label="Barres 3D des valeurs du CAC 40 : une zone par secteur, une colonne par valeur, hauteur égale à la confiance, couleur égale à la décision. Utilise le bouton Tableau pour la version lisible au clavier."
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
          {r ? `${r.name} · ${r.decision_type ?? "sans décision"} · confiance ${nf(r.confidence, 0)} % · ${signed(r.week_change_pct)} · ${r.sector ?? "—"}` : "Survole une colonne pour voir la valeur. Glisse pour tourner."}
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
        <span>Hauteur = confiance</span>
        {skipped > 0 && <span>{skipped} valeur(s) sans confiance, non affichée(s)</span>}
      </div>
    </div>
  );
}
