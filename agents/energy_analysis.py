"""Analyse du marché de l'énergie (page « Marché d'énergie ») : cours en base
+ actualités web (météo, conflits régionaux) résumés par le LLM de George,
même chaîne que `agents/strategic_report.py` (Tavily + Mistral)."""

from __future__ import annotations

import json
import logging
import time

from agents import mistral_client, web_search
from agents.web_search import WebSearchUnavailableError

logger = logging.getLogger(__name__)

PROMPT_NAME = "energy_analysis_system.txt"
CACHE_SECONDS = 6 * 3600  # protège le quota Tavily/Mistral : 4 recherches par génération
QUERIES = (
    ("Météo", "weather forecast cold snap heatwave hurricane impact oil gas demand"),
    ("Moyen-Orient", "Middle East conflict Iran Saudi Arabia Strait of Hormuz oil supply"),
    ("Eurasie / Russie / Europe", "Russia Ukraine sanctions gas pipeline Europe energy supply"),
    ("Chine / États-Unis", "China oil demand imports US shale production OPEC+ crude prices"),
)
RESULTS_PER_QUERY = 3
NEWS_DAYS = 7

_cache: dict = {"at": 0.0, "value": None, "key": None, "sources_at": 0.0, "sources": None}


def _sources() -> list[dict]:
    out, seen = [], set()
    for theme, query in QUERIES:
        try:
            results = web_search.search(query, max_results=RESULTS_PER_QUERY, days=NEWS_DAYS)
        except WebSearchUnavailableError as exc:
            logger.warning("Recherche énergie « %s » indisponible : %s", theme, exc)
            continue
        for r in results:
            if r["url"] and r["url"] not in seen:
                seen.add(r["url"])
                out.append({"n": len(out) + 1, "theme": theme, "titre": r["titre"], "url": r["url"], "extrait": r["extrait"][:500]})
    return out


def _cached_sources() -> list[dict]:
    """Sources gardées séparément : un échec Mistral ne refait pas les 4 recherches Tavily.
    Une liste vide (Tavily en panne ou quota épuisé) n'est jamais mise en cache."""
    if _cache["sources"] and time.time() - _cache["sources_at"] < CACHE_SECONDS:
        return _cache["sources"]
    sources = _sources()
    if sources:
        _cache.update(sources=sources, sources_at=time.time())
    return sources


def generate(prices: list[dict]) -> dict:
    """`{"analysis": markdown, "sources": [...], "generated_at": epoch}`.
    Lève `MistralUnavailableError` (503 via le handler dédié de `api/main.py`)."""
    # Clé = les cours : après l'import quotidien, l'analyse est refaite (les sources restent en cache).
    key = json.dumps(prices, sort_keys=True, default=str)
    if _cache["value"] and _cache["key"] == key and time.time() - _cache["at"] < CACHE_SECONDS:
        return _cache["value"]
    sources = _cached_sources()
    text = mistral_client.complete(
        mistral_client.load_system_prompt(PROMPT_NAME),
        json.dumps({"cours": prices, "extraits_web": sources}, ensure_ascii=False, default=str),
        model=mistral_client.MODEL_LARGE,
        temperature=0.2,
    )
    value = {"analysis": text.strip(), "sources": [{"n": s["n"], "titre": s["titre"], "url": s["url"]} for s in sources], "generated_at": int(time.time())}
    if sources:  # pas de cache pour une analyse sans aucune source web
        _cache.update(at=time.time(), value=value, key=key)
    return value
