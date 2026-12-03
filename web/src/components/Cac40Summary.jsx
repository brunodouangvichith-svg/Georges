import { mainSector, sectorColor } from "./cac40Display";

// Bandeau de synthèse : répartition par décision et par secteur des valeurs
// affichées (filtres appliqués), avant de descendre dans la liste.
export default function Cac40Summary({ groups, rows }) {
  const bySector = new Map();
  for (const r of rows) bySector.set(mainSector(r.sector), (bySector.get(mainSector(r.sector)) ?? 0) + 1);
  const sectors = [...bySector].sort((a, b) => b[1] - a[1]);
  if (rows.length === 0) return null;
  return (
    <div className="flex flex-col gap-2 text-[12px]" aria-label="Synthèse des valeurs affichées" role="group">
      <div className="flex flex-wrap gap-2">
        {groups.map((g) => (
          <span key={g.key} className="border rounded-md px-2 py-0.5" style={{ borderColor: "var(--hairline)" }}>
            {g.label} <strong className="mono">{g.rows.length}</strong>
          </span>
        ))}
      </div>
      <div aria-hidden="true" className="flex h-2 rounded-full overflow-hidden" style={{ background: "var(--hairline)" }}>
        {sectors.map(([name, n]) => (
          <span key={name} title={`${name} : ${n}`} style={{ width: `${(n / rows.length) * 100}%`, background: sectorColor(name) }} />
        ))}
      </div>
      <ul className="m-0 p-0 list-none flex flex-wrap gap-x-3 gap-y-1" style={{ color: "var(--text-dim)" }}>
        {sectors.map(([name, n]) => (
          <li key={name} className="flex items-center gap-1.5">
            <span aria-hidden="true" className="inline-block rounded-full" style={{ width: 8, height: 8, background: sectorColor(name) }} />
            {name} ({n})
          </li>
        ))}
      </ul>
    </div>
  );
}
