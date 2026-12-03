"""Endpoint `/energy-prices` — dernier instantané connu de chaque matière
première suivie (Brent, WTI, gaz naturel, produits raffinés), alimenté par
`ingestion/energy_prices.py` (OilPriceAPI, import quotidien planifié via
GitHub Actions). Liste brute, pas de `Page[T]` — même précédent que
`GET /baskets` (6 lignes au maximum)."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from agents import energy_analysis
from api.deps import get_db
from api.ratelimit import rate_limit
from api.schemas import EnergyAnalysisOut, EnergyPriceOut
from ingestion.models import EnergyPriceSnapshot

router = APIRouter(prefix="/energy-prices", tags=["energy"])


def _latest(db: Session):
    """`DISTINCT ON (commodity_code)` (spécifique Postgres, déjà le seul
    moteur ciblé par ce projet) trié par `snapshot_date` décroissant : la
    ligne la plus récente par matière première, pas tout l'historique."""
    stmt = (
        select(EnergyPriceSnapshot)
        .distinct(EnergyPriceSnapshot.commodity_code)
        .order_by(EnergyPriceSnapshot.commodity_code, EnergyPriceSnapshot.snapshot_date.desc())
    )
    return db.execute(stmt).scalars().all()


@router.get("", response_model=list[EnergyPriceOut])
def list_energy_prices(db: Session = Depends(get_db)):
    return _latest(db)


@router.post("/analysis", response_model=EnergyAnalysisOut, dependencies=[Depends(rate_limit("energy_analysis", 5, 600))])
def energy_analysis_endpoint(db: Session = Depends(get_db)):
    """Analyse IA (météo + conflits régionaux), mise en cache 6 h côté serveur."""
    prices = [
        {"matiere": p.commodity_code, "prix": float(p.price), "devise": p.currency, "variation_24h_pct": p.change_24h_pct}
        for p in _latest(db)
    ]
    db.close()  # libère la connexion avant les appels web/LLM (pool 2 + 2, voir CLAUDE.md)
    return energy_analysis.generate(prices)
