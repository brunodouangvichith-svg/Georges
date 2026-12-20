// Cycle de Benner (GET /cycles/benner, engine/benner_cycle.py) : la carte de
// 1875 redessinée — sommets = années de vente, creux = années d'achat.

const HEIGHT = 190;
const TOP = 52;
const BOTTOM = 150;
const YEAR_WIDTH = 7.4;
const MARGIN = 24;

function Message({ children, color = "var(--text-dim)" }) {
  return (
    <div className="text-[12px]" style={{ color }}>
      {children}
    </div>
  );
}

function Chart({ cycle }) {
  const { year, buy_years: buys, sell_years: sells, panic_years: panics } = cycle;
  const first = buys[0];
  const last = buys[buys.length - 1];
  const width = (last - first) * YEAR_WIDTH + 2 * MARGIN;
  const x = (y) => MARGIN + (y - first) * YEAR_WIDTH;
  const points = [...buys.map((y) => [y, BOTTOM]), ...sells.map((y) => [y, TOP])].sort((a, b) => a[0] - b[0]);

  return (
    <div className="overflow-x-auto gd-scrollbar" tabIndex={0} role="group" aria-label="Graphique du cycle, défilement horizontal">
      <svg
        role="img"
        aria-label={`Cycle de Benner de ${first} à ${last}. Années de vente : ${sells.join(", ")}. Années d'achat : ${buys.join(", ")}. Années de panique : ${panics.join(", ")}.`}
        width={width}
        height={HEIGHT}
        viewBox={`0 0 ${width} ${HEIGHT}`}
        fontSize="10"
        textAnchor="middle"
      >
        <polyline points={points.map(([y, h]) => `${x(y)},${h}`).join(" ")} fill="none" stroke="var(--accent)" strokeWidth="1.5" />
        {panics.map((y) => (
          <text key={`p${y}`} x={x(y)} y={16} fill="var(--negative)">
            ▲ {y}
          </text>
        ))}
        {sells.map((y) => (
          <text key={`s${y}`} x={x(y)} y={TOP - 8} fill="var(--warning)">
            {y}
          </text>
        ))}
        {buys.map((y) => (
          <text key={`b${y}`} x={x(y)} y={BOTTOM + 14} fill="var(--positive)">
            {y}
          </text>
        ))}
        {year >= first && year <= last && (
          <g>
            <line x1={x(year)} x2={x(year)} y1={24} y2={BOTTOM + 20} stroke="var(--text)" strokeDasharray="3 3" />
            <text x={x(year)} y={HEIGHT - 4} fill="var(--text)" fontWeight="700">
              {year}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}

export default function BennerPanel({ query }) {
  const cycle = query.data;
  return (
    <section aria-label="Cycle de Benner" className="gd-panel min-w-0">
      <h2 className="display m-0 text-[14px] font-semibold">Cycle de Benner</h2>
      {query.isLoading && <Message>Chargement…</Message>}
      {query.isError && <Message color="var(--negative)">Impossible de charger le cycle de Benner.</Message>}
      {cycle && (
        <>
          <div className="text-[13px] font-semibold">
            {cycle.year} — {cycle.phase_label ?? "hors de la période couverte par la carte"}
            {cycle.is_panic_year ? " (année de panique)" : ""}
          </div>
          <Message>
            Prochaines années — achat : {cycle.next_buy_year ?? "—"} · vente : {cycle.next_sell_year ?? "—"} · panique :{" "}
            {cycle.next_panic_year ?? "—"}
          </Message>
          <Chart cycle={cycle} />
          <Message>
            <span style={{ color: "var(--warning)" }}>Haut : vendre</span> ·{" "}
            <span style={{ color: "var(--positive)" }}>bas : acheter</span> ·{" "}
            <span style={{ color: "var(--negative)" }}>▲ panique</span>. {cycle.disclaimer}
          </Message>
        </>
      )}
    </section>
  );
}
