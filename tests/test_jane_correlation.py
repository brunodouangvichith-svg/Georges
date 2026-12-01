"""Corrélation avis de Jane / issues : pure, sans DB."""

import datetime as dt

from engine.jane_correlation import MIN_SAMPLES, build_pairs, correlate, skepticism_score

T = dt.datetime(2026, 1, 10, tzinfo=dt.timezone.utc)


def test_skepticism_score_signs_and_neutral():
    assert skepticism_score("Attention : risque élevé, signal fragile.") > 0.5
    assert skepticism_score("Le signal est cohérent et solide, il confirme la tendance.") < -0.5
    assert skepticism_score("") == 0.0
    assert skepticism_score("Rien à signaler.") == 0.0


def test_correlation_negative_when_sceptic_notes_precede_losses():
    pairs = [(0.9, -4.0), (0.8, -3.0), (0.7, -2.0), (-0.5, 3.0), (-0.8, 5.0), (-0.9, 4.0)]
    r = correlate(pairs)
    assert r["correlation"] < -0.9
    assert r["sceptical"]["avg_pnl_pct"] < 0 < r["other"]["avg_pnl_pct"]
    assert r["sceptical"]["win_rate_pct"] == 0.0 and r["other"]["win_rate_pct"] == 100.0


def test_small_sample_is_flagged_not_significant_and_degenerate_cases_are_none():
    assert correlate([(0.9, -1.0), (0.1, 2.0)])["correlation"] is None  # moins de 3 points
    assert correlate([(0.5, 1.0)] * 5)["correlation"] is None  # aucune variance
    assert correlate([(0.9, -1.0)] * 3 + [(0.1, 2.0)])["significant"] is False
    assert correlate([(float(i % 2), float(i)) for i in range(MIN_SAMPLES)])["significant"] is True
    empty = correlate([])
    assert empty["n"] == 0 and empty["sceptical"]["avg_pnl_pct"] is None


def test_build_pairs_ignores_opinions_written_after_close_open_outcomes_and_unclosed():
    outcomes = [
        {"decision_id": 1, "result": "stop_loss_hit", "evaluated_at": T, "pnl_pct": -5.0},
        {"decision_id": 2, "result": "open", "evaluated_at": T, "pnl_pct": 3.0},  # position encore ouverte
        {"decision_id": 3, "result": "take_profit_hit", "evaluated_at": T, "pnl_pct": 8.0},
    ]
    before, after = T - dt.timedelta(days=2), T + dt.timedelta(days=1)
    opinions = [
        {"decision_id": 1, "content": "Attention, risque.", "created_at": before},
        {"decision_id": 2, "content": "Attention, risque.", "created_at": before},
        {"decision_id": 3, "content": "Signal solide et cohérent.", "created_at": after},  # postérieur à la clôture : hindsight
    ]
    pairs = build_pairs(opinions, outcomes)
    assert len(pairs) == 1
    assert pairs[0][0] > 0 and pairs[0][1] == -5.0


def test_build_pairs_keeps_the_latest_opinion_before_close():
    outcomes = [{"decision_id": 1, "result": "take_profit_hit", "evaluated_at": T, "pnl_pct": 6.0}]
    opinions = [
        {"decision_id": 1, "content": "Attention, risque.", "created_at": T - dt.timedelta(days=5)},
        {"decision_id": 1, "content": "Signal solide, il confirme.", "created_at": T - dt.timedelta(days=1)},
    ]
    (pair,) = build_pairs(opinions, outcomes)
    assert pair[0] < 0


def test_run_reads_real_tables_end_to_end(database_url):
    """La requête SQL de `run()` : seules les décisions `cloturee` comptent, et
    un avis écrit après la clôture est exclu."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    from engine.jane_correlation import run
    from ingestion.models import Decision, DecisionOutcome, JaneSecondOpinion, Security

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "head")
    try:
        engine = create_engine(database_url, future=True)
        closed_at = dt.datetime(2026, 1, 10, tzinfo=dt.timezone.utc)
        with engine.begin() as conn:
            conn.execute(Security.__table__.insert(), [{"symbol": "AAA.PA", "name": "A", "country": "FR", "currency": "EUR", "sector": "S", "theme": "CAC 40"}])
            for status in ("cloturee", "confirmee"):
                conn.execute(
                    Decision.__table__.insert(),
                    [{"symbol": "AAA.PA", "decision_type": "Achat", "status": status, "entry_price": 100.0, "confidence": 70.0}],
                )
            ids = [r[0] for r in conn.execute(Decision.__table__.select().with_only_columns(Decision.id).order_by(Decision.id))]
            for decision_id in ids:
                conn.execute(DecisionOutcome.__table__.insert(), [{"decision_id": decision_id, "evaluated_at": closed_at, "result": "stop_loss_hit", "pnl_pct": -5.0}])
                conn.execute(JaneSecondOpinion.__table__.insert(), [{"decision_id": decision_id, "content": "Attention, risque.", "created_at": closed_at - dt.timedelta(days=1)}])
        report = run()
        assert report["n"] == 1  # la décision "confirmee" est ignorée
        assert report["sceptical"]["count"] == 1 and report["sceptical"]["avg_pnl_pct"] == -5.0
        assert report["significant"] is False
    finally:
        command.downgrade(cfg, "base")
