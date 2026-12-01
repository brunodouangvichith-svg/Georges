"""Dimensionnement d'une position et plan de pyramidage — pur, sans DB ni LLM.

Même principe que `engine/portfolio_allocation.py` : un calcul d'argent se fait
en Python, jamais par un modèle de langage. Ne place aucun ordre : c'est une
proposition de taille que l'investisseur valide ou non (comme tout le cycle de
décision, Phase 6).

**Risque fixe par trade** : on fixe la perte maximale acceptée si le stop-loss
est touché (`risk_pct` du capital, 1 % par défaut — règle classique) et on en
déduit la quantité : ``quantité = capital x risk_pct / |entrée - stop|``,
tronquée à l'entier (pas d'action fractionnée). Plafonnée à `max_position_pct`
du capital pour qu'un stop très serré ne produise pas une position énorme.

**Pyramidage de Livermore** (George_AnalyseTechnique_Kabbaj_Synthese.md) :
n'ajouter qu'à une position *gagnante*, par tranches décroissantes, jamais pour
moyenner une perte. Une tranche supplémentaire se déclenche à +1R, +2R... du
prix d'entrée (R = distance entrée-stop) et le stop de l'ensemble remonte alors
à l'entrée (point mort) : le risque total ne dépasse jamais celui de la
première tranche.
"""

import math

DEFAULT_RISK_PCT = 1.0
DEFAULT_MAX_POSITION_PCT = 20.0
PYRAMID_WEIGHTS = (0.5, 0.3, 0.2)  # part de la quantité totale par tranche, décroissante


def size_position(
    capital: float,
    entry_price: float,
    stop_loss: float,
    risk_pct: float = DEFAULT_RISK_PCT,
    max_position_pct: float = DEFAULT_MAX_POSITION_PCT,
) -> dict:
    """Quantité, montant investi et perte maximale. `ValueError` si une entrée
    est inutilisable (capital/prix non positifs, stop égal à l'entrée)."""
    if capital <= 0 or entry_price <= 0 or stop_loss <= 0:
        raise ValueError("Capital, prix d'entrée et stop-loss doivent être strictement positifs.")
    if not 0 < risk_pct <= 100 or not 0 < max_position_pct <= 100:
        raise ValueError("risk_pct et max_position_pct doivent être dans ]0, 100].")
    risk_per_share = abs(entry_price - stop_loss)
    if risk_per_share == 0:
        raise ValueError("Le stop-loss est égal au prix d'entrée : risque nul, taille indéfinie.")

    by_risk = math.floor(capital * risk_pct / 100 / risk_per_share)
    by_cap = math.floor(capital * max_position_pct / 100 / entry_price)
    quantity = min(by_risk, by_cap)
    return {
        "quantity": quantity,
        "amount": round(quantity * entry_price, 2),
        "risk_amount": round(quantity * risk_per_share, 2),
        "capped": quantity < by_risk,  # le plafond de position a réduit la taille issue du risque
        "risk_per_share": round(risk_per_share, 4),
    }


def pyramid_plan(entry_price: float, stop_loss: float, quantity: int, bullish: bool) -> list[dict]:
    """Tranches d'une position de `quantity` actions : la première à l'entrée,
    les suivantes à +k R dans le sens de la décision. La somme des tranches vaut
    toujours `quantity` (la première absorbe l'arrondi). Une tranche de taille
    nulle (quantité trop petite) est omise."""
    r = abs(entry_price - stop_loss)
    sign = 1 if bullish else -1
    later = [math.floor(quantity * w) for w in PYRAMID_WEIGHTS[1:]]
    sizes = [quantity - sum(later), *later]
    plan = []
    for k, size in enumerate(sizes):
        if size <= 0:
            continue
        plan.append(
            {
                "tranche": k + 1,
                "trigger_price": round(entry_price + sign * k * r, 4),
                "quantity": size,
                "stop_after": round(stop_loss if k == 0 else entry_price, 4),
            }
        )
    return plan
