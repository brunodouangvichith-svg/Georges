import { eur, nf } from "../lib/format";

// Mini-graphiques du tableau Trading : courbe des dernières séances et jauge
// stop / entrée / objectif. Décoratifs (aria-hidden) : la valeur exacte est
// donnée en texte masqué pour les lecteurs d'écran.

const UP = "var(--positive)";
const DOWN = "var(--negative)";

export function Sparkline({ values, width = 84, height = 24 }) {
  const pts = (values ?? []).filter((v) => v != null);
  if (pts.length < 2) return <span style={{ color: "var(--text-dim)" }}>—</span>;
  const min = Math.min(...pts);
  const max = Math.max(...pts);
  const span = max - min || 1;
  const xy = pts.map((v, i) => [(i / (pts.length - 1)) * width, height - 2 - ((v - min) / span) * (height - 4)]);
  const color = pts[pts.length - 1] >= pts[0] ? UP : DOWN;
  const change = (pts[pts.length - 1] / pts[0] - 1) * 100;
  return (
    <span className="inline-flex align-middle">
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-hidden="true">
        <polyline points={xy.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")} fill="none" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
        <circle cx={xy[xy.length - 1][0]} cy={xy[xy.length - 1][1]} r="2" fill={color} />
      </svg>
      <span className="sr-only">
        {nf(change, 1)} % sur {pts.length} séances
      </span>
    </span>
  );
}

// Position du cours entre le stop et l'objectif ; le trait fin marque l'entrée.
// Marche pour une position acheteuse (stop < entrée < objectif) comme vendeuse.
export function LevelsGauge({ stop, entry, target, close, width = 110 }) {
  if (stop == null || target == null || stop === target) return <span style={{ color: "var(--text-dim)" }}>—</span>;
  const lo = Math.min(stop, target);
  const hi = Math.max(stop, target);
  const pos = (v) => Math.min(100, Math.max(0, ((v - lo) / (hi - lo)) * 100));
  const stopLeft = stop < target;
  const risk = entry != null && close != null ? Math.abs(entry - stop) : null;
  const reward = entry != null ? Math.abs(target - entry) : null;
  const rr = risk && reward ? reward / risk : null;
  const text = `Stop ${eur(stop)}, objectif ${eur(target)}${entry != null ? `, entrée ${eur(entry)}` : ""}${close != null ? `, cours ${eur(close)}` : ""}`;
  return (
    <span className="inline-flex flex-col items-start gap-0.5" title={text}>
      <span aria-hidden="true" className="relative block rounded-full" style={{ width, height: 6, background: `linear-gradient(to right, color-mix(in srgb, ${stopLeft ? DOWN : UP} 45%, transparent), color-mix(in srgb, ${stopLeft ? UP : DOWN} 45%, transparent))` }}>
        {entry != null && <span className="absolute top-[-2px] block" style={{ left: `${pos(entry)}%`, width: 1.5, height: 10, background: "var(--text-dim)" }} />}
        {close != null && <span className="absolute block rounded-full" style={{ left: `calc(${pos(close)}% - 4px)`, top: -1, width: 8, height: 8, background: "var(--text)", border: "1px solid var(--bg, #0e1424)" }} />}
      </span>
      <span aria-hidden="true" className="mono text-[10.5px]" style={{ color: "var(--text-dim)" }}>
        {nf(stop, 1)} → {nf(target, 1)}
        {rr != null && ` · R/R ${nf(rr, 1)}`}
      </span>
      <span className="sr-only">{text}</span>
    </span>
  );
}
