import { useMemo, useState } from "react";
import Cac40Bars3D from "./Cac40Bars3D";
import Cac40Heatmap from "./Cac40Heatmap";
import Cac40Summary from "./Cac40Summary";
import { CONFIDENCE_LEGEND, mainSector, sectorColor } from "./cac40Display";
import { LevelsGauge, Sparkline } from "./TradeMiniCharts";
import { decisionTagClass, scoreColor } from "../data";
import { dateFr, eur, nf, signed } from "../lib/format";

// Tableau des valeurs du CAC 40 (onglet "Trading"). C'est un instantané : il
// vient de `data.cac40` du dernier rapport stratégique
// (agents/strategic_report.py), d'où la date affichée — il ne change qu'à la
// génération d'un nouveau rapport depuis l'onglet "Rapport".

const changeColor = (value) => (value == null || value === 0 ? "var(--text-dim)" : value > 0 ? "var(--positive)" : "var(--negative)");

const COLUMNS = [
  { key: "name", label: "Valeur", render: (r) => <span title={r.symbol}>{r.name}</span> },
  {
    key: "sector",
    label: "Secteur",
    render: (r) => (
      <span className="inline-flex items-center gap-1.5" title={r.sector}>
        <span aria-hidden="true" className="inline-block rounded-full" style={{ width: 8, height: 8, background: sectorColor(r.sector) }} />
        {mainSector(r.sector)}
      </span>
    ),
  },
  { key: "close", label: "Clôture", align: "right", render: (r) => eur(r.close) },
  { key: "spark", label: "20 séances", sortable: false, render: (r) => <Sparkline values={r.spark} /> },
  { key: "week_change_pct", label: "5 séances", align: "right", render: (r) => <span style={{ color: changeColor(r.week_change_pct) }}>{signed(r.week_change_pct)}</span> },
  { key: "decision_type", label: "Décision", render: (r) => (r.decision_type ? <span className={decisionTagClass(r.decision_type)}>{r.decision_type}</span> : "—") },
  { key: "levels", label: "Stop → objectif", sortable: false, render: (r) => <LevelsGauge stop={r.stop_loss} entry={r.entry_price} target={r.take_profit} close={r.close} /> },
  { key: "confidence", label: "Confiance", align: "right", render: (r) => <ConfidenceBar value={r.confidence} /> },
  { key: "pattern_type", label: "Figure" },
];

function ConfidenceBar({ value }) {
  if (value == null) return "—";
  return (
    <span className="inline-flex items-center justify-end gap-2">
      <span aria-hidden="true" className="inline-block h-1.5 w-14 rounded-full overflow-hidden" style={{ background: "var(--hairline)" }}>
        <span className="block h-full" style={{ width: `${Math.min(100, Math.max(0, value))}%`, background: scoreColor(value) }} />
      </span>
      <span>{nf(value, 0)} %</span>
    </span>
  );
}

// Regroupement par décision : "Renforcer" est une variante d'achat (même tag que "Achat").
const GROUPS = [
  { key: "achat", label: "Achat", match: (d) => d === "Achat" || d === "Renforcer" },
  { key: "surveiller", label: "Surveiller", match: (d) => d === "Surveiller" },
  { key: "alleger", label: "Alléger", match: (d) => d != null && d !== "Achat" && d !== "Renforcer" && d !== "Surveiller" },
  { key: "none", label: "Sans décision", match: (d) => d == null },
];

const MIN_CONFIDENCE_OPTIONS = [0, 50, 65, 75];

// Les valeurs manquantes vont toujours en bas, quel que soit le sens du tri.
function compareRows(a, b, key, dir) {
  const x = a[key];
  const y = b[key];
  if (x == null && y == null) return 0;
  if (x == null) return 1;
  if (y == null) return -1;
  const c = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), "fr");
  return dir === "asc" ? c : -c;
}

function Message({ children, color = "var(--text-dim)" }) {
  return (
    <div className="text-[12px]" style={{ color }}>
      {children}
    </div>
  );
}

export default function Cac40Panel({ query }) {
  const report = query.data;
  const rows = useMemo(() => report?.data?.cac40 ?? [], [report]);
  const [sort, setSort] = useState({ key: "confidence", dir: "desc" });
  const [figure, setFigure] = useState("");
  const [minConfidence, setMinConfidence] = useState(0);
  const [collapsed, setCollapsed] = useState({});
  const [mode, setMode] = useState("table");

  const figures = useMemo(() => [...new Set(rows.map((r) => r.pattern_type).filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr")), [rows]);
  const visible = useMemo(
    () => rows.filter((r) => (!figure || r.pattern_type === figure) && (minConfidence === 0 || (r.confidence ?? -1) >= minConfidence)),
    [rows, figure, minConfidence],
  );
  const groups = useMemo(
    () =>
      GROUPS.map((g) => ({
        ...g,
        rows: visible.filter((r) => g.match(r.decision_type)).sort((a, b) => compareRows(a, b, sort.key, sort.dir)),
      })).filter((g) => g.rows.length > 0),
    [visible, sort],
  );
  const toggleSort = (key) => setSort((s) => (s.key === key ? { key, dir: s.dir === "asc" ? "desc" : "asc" } : { key, dir: key === "name" || key === "sector" || key === "pattern_type" ? "asc" : "desc" }));
  return (
    <section aria-label="Valeurs du CAC 40" className="gd-panel min-w-0">
      <h2 className="display m-0 text-[14px] font-semibold">Valeurs du CAC 40{report ? ` (${rows.length})` : ""}</h2>
      {query.isLoading && <Message>Chargement…</Message>}
      {query.isError && <Message color="var(--negative)">Impossible de charger les valeurs du CAC 40.</Message>}
      {!query.isLoading && !query.isError && !report && (
        <Message>Aucune donnée pour l'instant : génère un rapport dans l'onglet « Rapport ».</Message>
      )}
      {report && (
        <>
          <Message>
            Données du rapport du {dateFr(report.created_at)}. Décision = dernière décision de George sur la valeur à cette date (figure détectée et
            confiance). Ce ne sont pas des recommandations personnalisées.
          </Message>
          {rows.length > 0 && <Cac40Summary groups={groups} rows={visible} />}
          {rows.length > 0 && (
            <div className="flex flex-wrap items-center gap-3 text-[12px]" style={{ color: "var(--text-dim)" }}>
              <label className="flex items-center gap-1.5">
                Figure
                <select className="gd-btn" value={figure} onChange={(e) => setFigure(e.target.value)}>
                  <option value="">Toutes</option>
                  {figures.map((f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex items-center gap-1.5">
                Confiance min.
                <select className="gd-btn" value={minConfidence} onChange={(e) => setMinConfidence(Number(e.target.value))}>
                  {MIN_CONFIDENCE_OPTIONS.map((v) => (
                    <option key={v} value={v}>
                      {v === 0 ? "Toutes" : `≥ ${v} %`}
                    </option>
                  ))}
                </select>
              </label>
              <span role="status">
                {visible.length} / {rows.length} valeurs
              </span>
              <span className="flex items-center gap-2" aria-label="Légende de la confiance">
                Confiance :
                {CONFIDENCE_LEGEND.map((l) => (
                  <span key={l.label} className="flex items-center gap-1">
                    <span aria-hidden="true" className="inline-block rounded-full" style={{ width: 8, height: 8, background: l.color }} />
                    {l.label}
                  </span>
                ))}
              </span>
              <div className="ml-auto flex gap-1.5" role="group" aria-label="Affichage">
                <button type="button" className="gd-btn" aria-pressed={mode === "table"} onClick={() => setMode("table")}>
                  Tableau
                </button>
                <button type="button" className="gd-btn" aria-pressed={mode === "map"} onClick={() => setMode("map")}>
                  Carte
                </button>
                <button type="button" className="gd-btn" aria-pressed={mode === "3d"} onClick={() => setMode("3d")}>
                  3D
                </button>
              </div>
            </div>
          )}
          {rows.length === 0 ? (
            <Message>Aucune valeur du CAC 40 en base.</Message>
          ) : mode === "map" ? (
            <Cac40Heatmap rows={visible} />
          ) : mode === "3d" ? (
            <Cac40Bars3D rows={visible} />
          ) : (
            <div className="overflow-x-auto gd-scrollbar" tabIndex={0} role="region" aria-label="Valeurs du CAC 40">
              <table className="w-full text-[12.5px] border-collapse" style={{ minWidth: 760 }}>
                <caption className="sr-only">Valeurs du CAC 40</caption>
                <thead>
                  <tr>
                    {COLUMNS.map((c) => (
                      <th
                        key={c.key}
                        scope="col"
                        aria-sort={c.sortable === false ? undefined : sort.key === c.key ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}
                        className={`py-1.5 px-2 font-medium border-b ${c.align === "right" ? "text-right" : "text-left"} ${c.key === "name" ? "sticky left-0 z-10" : ""}`}
                        style={{ borderColor: "var(--hairline)", color: "var(--text-dim)", ...(c.key === "name" ? { background: "var(--panel)" } : {}) }}
                      >
                        {c.sortable === false ? (
                          c.label
                        ) : (
                          <button type="button" onClick={() => toggleSort(c.key)} className="font-medium cursor-pointer py-1" style={{ color: "inherit", minHeight: 24 }}>
                            {c.label}
                            <span aria-hidden="true">{sort.key === c.key ? (sort.dir === "asc" ? " ▲" : " ▼") : ""}</span>
                          </button>
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                {groups.length === 0 && (
                  <tbody>
                    <tr>
                      <td colSpan={COLUMNS.length} className="py-3 px-2" style={{ color: "var(--text-dim)" }}>
                        Aucune valeur ne correspond aux filtres.
                      </td>
                    </tr>
                  </tbody>
                )}
                {groups.map((g) => (
                  <tbody key={g.key}>
                    <tr>
                      <th scope="rowgroup" colSpan={COLUMNS.length} className="text-left py-1.5 px-2 border-b" style={{ borderColor: "var(--hairline)" }}>
                        <button
                          type="button"
                          aria-expanded={!collapsed[g.key]}
                          onClick={() => setCollapsed((c) => ({ ...c, [g.key]: !c[g.key] }))}
                          className="cursor-pointer font-medium py-1"
                          style={{ color: "inherit", minHeight: 24 }}
                        >
                          <span aria-hidden="true">{collapsed[g.key] ? "▸" : "▾"} </span>
                          {g.label} ({g.rows.length})
                        </button>
                      </th>
                    </tr>
                    {!collapsed[g.key] &&
                      g.rows.map((row) => (
                        <tr key={row.symbol}>
                          {COLUMNS.map((c) => (
                            <td
                              key={c.key}
                              className={`py-1 px-2 border-b ${c.align === "right" ? "text-right mono" : ""} ${c.key === "name" ? "sticky left-0 z-10 font-medium" : ""}`}
                              style={{ borderColor: "var(--hairline)", ...(c.key === "name" ? { background: "var(--panel)" } : {}) }}
                            >
                              {c.render ? c.render(row) : row[c.key] ?? "—"}
                            </td>
                          ))}
                        </tr>
                      ))}
                  </tbody>
                ))}
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
