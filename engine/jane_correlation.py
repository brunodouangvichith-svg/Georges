"""Le scepticisme de Jane prédit-il de moins bonnes issues ? (TODO.md)

Croise chaque second avis de Jane (`jane_second_opinions`) avec le résultat
réalisé de la même décision (`decision_outcomes`, décisions `cloturee` seulement
— voir `engine/performance.py` pour ce qui compte comme « réalisé »).

La question ouverte du TODO — comment chiffrer le scepticisme d'un texte libre —
est tranchée ici par un score à mots-clés, déterministe et sans appel LLM : il
est reproductible et gratuit, au prix de rater les formulations sans ces
termes. Un juge LLM (note de -1 à +1) reste possible plus tard ; `skepticism_score`
est le seul point à remplacer.

Garde-fous : un second avis écrit APRÈS la clôture est ignoré (il connaîtrait
déjà l'issue) ; en dessous de `MIN_SAMPLES` décisions, le résultat est marqué
`significant: False` et ne doit pas être interprété — c'est le cas tant qu'assez
de décisions n'ont pas été closes.

Usage :
    python -m engine.jane_correlation
"""

from __future__ import annotations

import numpy as np

from engine.performance import latest_realised_outcomes

MIN_SAMPLES = 30
SKEPTIC_THRESHOLD = 0.2

SKEPTIC_MARKERS = (
    "risque", "prudence", "prudent", "attention", "doute", "fragile", "faible", "méfi", "réserve",
    "contradict", "contraire", "insuffisant", "sceptique", "invalid", "échec", "fausse", "pas de confirmation",
    "divergen", "incertain", "limite",
)
SUPPORT_MARKERS = (
    "confirme", "cohérent", "solide", "favorable", "renforce", "valide", "convaincant", "robuste",
    "pertinent", "appuie", "corrobore",
)


def skepticism_score(text: str) -> float:
    """-1 (entièrement favorable) à +1 (entièrement sceptique) ; 0 sans marqueur
    ou à égalité. Compte les occurrences de marqueurs dans le texte en minuscules."""
    lowered = (text or "").lower()
    doubt = sum(lowered.count(m) for m in SKEPTIC_MARKERS)
    support = sum(lowered.count(m) for m in SUPPORT_MARKERS)
    total = doubt + support
    return 0.0 if total == 0 else (doubt - support) / total


def _mean(values: list[float]) -> float | None:
    return round(float(np.mean(values)), 2) if values else None


def _win_rate(values: list[float]) -> float | None:
    return round(sum(v > 0 for v in values) / len(values) * 100, 1) if values else None


def correlate(pairs: list[tuple[float, float]]) -> dict:
    """`pairs` : (score de scepticisme, pnl_pct réalisé) par décision. Un
    coefficient `correlation` NÉGATIF signifie que plus Jane est sceptique,
    pire est l'issue (elle aurait donc une valeur prédictive). `None` quand le
    calcul n'a pas de sens (moins de 3 points, ou aucune variance)."""
    n = len(pairs)
    scores = np.array([p[0] for p in pairs], dtype=float)
    pnls = np.array([p[1] for p in pairs], dtype=float)
    correlation = None
    if n >= 3 and scores.std() > 0 and pnls.std() > 0:
        correlation = round(float(np.corrcoef(scores, pnls)[0, 1]), 3)
    sceptic = [float(p) for s, p in pairs if s >= SKEPTIC_THRESHOLD]
    other = [float(p) for s, p in pairs if s < SKEPTIC_THRESHOLD]
    return {
        "n": n,
        "significant": n >= MIN_SAMPLES,
        "correlation": correlation,
        "sceptical": {"count": len(sceptic), "avg_pnl_pct": _mean(sceptic), "win_rate_pct": _win_rate(sceptic)},
        "other": {"count": len(other), "avg_pnl_pct": _mean(other), "win_rate_pct": _win_rate(other)},
    }


def build_pairs(opinions: list[dict], outcomes: list[dict]) -> list[tuple[float, float]]:
    """`opinions` : `decision_id`, `content`, `created_at`. `outcomes` : lignes
    `decision_outcomes` (`decision_id`, `result`, `evaluated_at`, `pnl_pct`).
    Par décision : le dernier avis antérieur à la clôture, face à l'issue réalisée."""
    closed = {o["decision_id"]: o for o in latest_realised_outcomes(outcomes)}
    latest: dict[int, dict] = {}
    for op in opinions:
        outcome = closed.get(op["decision_id"])
        if outcome is None or op["created_at"] >= outcome["evaluated_at"]:
            continue
        if op["decision_id"] not in latest or op["created_at"] > latest[op["decision_id"]]["created_at"]:
            latest[op["decision_id"]] = op
    return [(skepticism_score(op["content"]), float(closed[d]["pnl_pct"])) for d, op in latest.items()]


def run() -> dict:
    from sqlalchemy import select

    from ingestion.db import get_engine
    from ingestion.models import Decision, DecisionOutcome, JaneSecondOpinion

    engine = get_engine()
    with engine.begin() as conn:
        outcomes = [
            dict(r._mapping)
            for r in conn.execute(
                select(DecisionOutcome.decision_id, DecisionOutcome.result, DecisionOutcome.evaluated_at, DecisionOutcome.pnl_pct)
                .join(Decision, Decision.id == DecisionOutcome.decision_id)
                .where(Decision.status == "cloturee")
            )
        ]
        opinions = [
            dict(r._mapping)
            for r in conn.execute(select(JaneSecondOpinion.decision_id, JaneSecondOpinion.content, JaneSecondOpinion.created_at))
        ]
    return correlate(build_pairs(opinions, outcomes))


if __name__ == "__main__":
    report = run()
    print(report)
    if not report["significant"]:
        print(f"Échantillon trop petit ({report['n']} < {MIN_SAMPLES}) : ne pas interpréter ce résultat.")
