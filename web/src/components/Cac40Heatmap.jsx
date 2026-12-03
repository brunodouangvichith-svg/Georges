import { decisionTagClass } from "../data";
import { signed } from "../lib/format";
import { mainSector } from "./cac40Display";

// Carte des valeurs par secteur : couleur = variation sur 5 séances (plus
// l'écart est grand, plus la teinte est marquée). Tuiles de taille égale : la
// capitalisation n'est pas dans les données du rapport.
const tint = (pct) => {
  if (pct == null || pct === 0) return "var(--panel-alt)";
  const strength = 12 + Math.min(Math.abs(pct), 10) * 4.3;
  return `color-mix(in srgb, ${pct > 0 ? "var(--positive)" : "var(--negative)"} ${strength}%, var(--panel))`;
};

export default function Cac40Heatmap({ rows }) {
  const sectors = new Map();
  for (const r of rows) {
    const s = mainSector(r.sector);
    sectors.set(s, [...(sectors.get(s) ?? []), r]);
  }
  const ordered = [...sectors].sort((a, b) => b[1].length - a[1].length);
  return (
    <div className="flex flex-col gap-3">
      <p className="m-0 text-[11.5px]" style={{ color: "var(--text-dim)" }}>
        Couleur = variation sur 5 séances (vert hausse, rouge baisse). Tuiles de taille égale.
      </p>
      {ordered.map(([sector, items]) => (
        <section key={sector} aria-label={sector}>
          <h3 className="m-0 mb-1.5 text-[12px] font-medium" style={{ color: "var(--text-dim)" }}>
            {sector} ({items.length})
          </h3>
          <ul className="m-0 p-0 list-none grid gap-1.5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(128px, 1fr))" }}>
            {items.map((r) => (
              <li key={r.symbol} className="rounded-md p-2 flex flex-col gap-0.5 min-w-0 border" style={{ background: tint(r.week_change_pct), borderColor: "var(--hairline)" }}>
                <span className="text-[12.5px] font-semibold truncate" title={r.symbol}>
                  {r.name}
                </span>
                <span className="mono text-[12px]">{signed(r.week_change_pct)}</span>
                {r.decision_type && <span className={`${decisionTagClass(r.decision_type)} self-start`}>{r.decision_type}</span>}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
