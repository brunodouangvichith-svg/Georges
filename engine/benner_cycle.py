"""Cycle de Benner : la carte « Periods When to Make Money » attribuée à
Samuel Benner (1875), années recopiées telles qu'elles figurent sur la version
moderne fournie par l'utilisateur.

Repère historique uniquement : il n'est validé par aucune statistique et
n'entre ni dans le George Index, ni dans la confiance, ni dans les décisions.
"""

from __future__ import annotations

# "A" : années de paniques.
PANIC_YEARS = (1927, 1945, 1965, 1981, 1999, 2019, 2035, 2053)
# "B" : années fastes, prix hauts — moment de vendre.
SELL_YEARS = (1926, 1935, 1945, 1953, 1962, 1972, 1980, 1989, 1999, 2007, 2016, 2026, 2034, 2043, 2053)
# "C" : années difficiles, prix bas — moment d'acheter.
BUY_YEARS = (1924, 1931, 1942, 1951, 1958, 1969, 1978, 1985, 1996, 2005, 2012, 2023, 2032, 2039, 2050, 2059)

DISCLAIMER = (
    "Cycle publié en 1875 : repère historique sans validation statistique, "
    "sans effet sur les décisions de George."
)

_PHASE_LABELS = {
    "achat": "Années difficiles, prix bas : année d'achat",
    "vente": "Années fastes, prix hauts : année de vente",
    "hausse": "Entre achat et vente : conserver",
    "baisse": "Entre vente et achat : attendre",
}


def _phase(year: int) -> str | None:
    if not BUY_YEARS[0] <= year <= BUY_YEARS[-1]:
        return None
    if year in BUY_YEARS:
        return "achat"
    if year in SELL_YEARS:
        return "vente"
    last_buy = max(y for y in BUY_YEARS if y < year)
    last_sell = max((y for y in SELL_YEARS if y < year), default=0)
    return "hausse" if last_buy > last_sell else "baisse"


def _next(years: tuple[int, ...], year: int) -> int | None:
    """Première année de la série strictement après `year`."""
    return next((y for y in years if y > year), None)


def benner_status(year: int) -> dict:
    """Position de `year` dans le cycle ; `phase` vaut `None` hors de la carte."""
    phase = _phase(year)
    return {
        "year": year,
        "phase": phase,
        "phase_label": _PHASE_LABELS.get(phase),
        "is_panic_year": year in PANIC_YEARS,
        "next_buy_year": _next(BUY_YEARS, year),
        "next_sell_year": _next(SELL_YEARS, year),
        "next_panic_year": _next(PANIC_YEARS, year),
        "panic_years": list(PANIC_YEARS),
        "sell_years": list(SELL_YEARS),
        "buy_years": list(BUY_YEARS),
        "disclaimer": DISCLAIMER,
    }
