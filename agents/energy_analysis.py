"""Analyse du marché de l'énergie (page « Marché d'énergie ») : cours en base
+ actualités web (météo, conflits régionaux) résumés par le LLM de George,
même chaîne que `agents/strategic_report.py` (Tavily + Mistral)."""

from __future__ import annotations

import json
import logging
import re
import threading
import time

from agents import mistral_client, web_search
from agents.web_search import WebSearchUnavailableError

logger = logging.getLogger(__name__)

PROMPT_NAME = "energy_analysis_system.txt"
FILTER_PROMPT_NAME = "energy_sources_filter_system.txt"
FILTER_RETRY_SECONDS = 300  # après un échec du filtre : pas de nouvel essai avant 5 min (évite de doubler la latence en panne Mistral)
CACHE_SECONDS = 6 * 3600  # protège le quota Tavily/Mistral : 4 recherches par génération
QUERIES = (
    ("Météo", "weather forecast cold snap heatwave hurricane impact oil gas demand"),
    ("Moyen-Orient", "Middle East conflict Iran Saudi Arabia Strait of Hormuz oil supply"),
    ("Eurasie / Russie / Europe", "Russia Ukraine sanctions gas pipeline Europe energy supply"),
    ("Chine / États-Unis", "China oil demand imports US shale production OPEC+ crude prices"),
)
RESULTS_PER_QUERY = 3
NEWS_DAYS = 7

_cache: dict = {"at": 0.0, "value": None, "key": None, "sources_at": 0.0, "sources": None, "filtered": False, "filter_try_at": 0.0}


_lock = threading.Lock()  # FastAPI exécute les routes sync dans un pool de threads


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


_ARRAY = r"\[[\d,\s]*\]"


def _parse_keep(raw: str) -> set[int]:
    """Numéros retenus. La réponse attendue est un tableau seul sur sa ligne : on prend le
    dernier ; sinon (tableau au milieu d'une phrase) le dernier tableau du texte. Un « [3] »
    cité dans une note après la réponse ne la remplace donc plus. Lève IndexError/ValueError."""
    candidates = re.findall(rf"^\s*{_ARRAY}\s*$", raw, re.M) or re.findall(_ARRAY, raw)
    return {int(n) for n in json.loads(candidates[-1])}


def _filter_relevant(sources: list[dict]) -> list[dict] | None:
    """Contrôle de pertinence par le LLM (trader énergie) : écarte spam, hors-sujet et
    contenu non vérifiable, puis renumérote [n]. Renvoie `None` si le LLM échoue ou répond
    de façon illisible : l'appelant garde alors les sources brutes sans les mettre en cache."""
    brief = [{"n": s["n"], "theme": s["theme"], "titre": s["titre"], "url": s["url"], "extrait": s["extrait"][:300]} for s in sources]
    try:
        raw = mistral_client.complete(
            mistral_client.load_system_prompt(FILTER_PROMPT_NAME),
            # \u003c échappé : une source ne peut pas refermer la balise <sources>
            f"<sources>\n{json.dumps(brief, ensure_ascii=False).replace('<', chr(92) + 'u003c')}\n</sources>",
            temperature=0,
            allow_fallback=False,
        )
        keep = _parse_keep(raw)
    except (mistral_client.MistralUnavailableError, IndexError, ValueError, TypeError):
        logger.warning("Contrôle de pertinence des sources énergie indisponible : sources brutes, sans cache")
        return None
    kept = [s | {"n": i} for i, s in enumerate((s for s in sources if s["n"] in keep), 1)]
    logger.info("Sources énergie pertinentes : %d/%d", len(kept), len(sources))
    return kept


def _cached_sources() -> tuple[list[dict], bool]:
    """Sources gardées séparément : un échec Mistral ne refait pas les 4 recherches Tavily.
    Pas de cache si Tavily ne renvoie rien (panne, quota). Si le filtre échoue, les sources
    brutes sont gardées (`filtered=False`) et seul le filtre est retenté, après FILTER_RETRY_SECONDS.
    Un filtre qui ne garde rien est mis en cache (sinon chaque clic refait 4 recherches).
    Renvoie `(sources, filtrées)`. Le verrou sérialise les requêtes concurrentes : la seconde
    attend puis lit le cache au lieu de relancer 4 recherches Tavily."""
    with _lock:
        return _cached_sources_locked()


def _cached_sources_locked() -> tuple[list[dict], bool]:
    fresh = _cache["sources"] is not None and time.time() - _cache["sources_at"] < CACHE_SECONDS
    if fresh and (_cache["filtered"] or time.time() - _cache["filter_try_at"] < FILTER_RETRY_SECONDS):
        return _cache["sources"], _cache["filtered"]
    raw = _cache["sources"] if fresh else _sources()
    if not raw:
        return raw, False
    sources = _filter_relevant(raw)
    _cache.update(sources=raw if sources is None else sources, filtered=sources is not None,
                  sources_at=_cache["sources_at"] if fresh else time.time(), filter_try_at=time.time())
    return _cache["sources"], _cache["filtered"]


def generate(prices: list[dict]) -> dict:
    """`{"analysis": markdown, "sources": [...], "generated_at": epoch}`.
    Lève `MistralUnavailableError` (503 via le handler dédié de `api/main.py`)."""
    # Clé = les cours : après l'import quotidien, l'analyse est refaite (les sources restent en cache).
    key = json.dumps(prices, sort_keys=True, default=str)
    with _lock:
        if _cache["value"] and _cache["key"] == key and time.time() - _cache["at"] < CACHE_SECONDS:
            return _cache["value"]
    sources, filtered = _cached_sources()
    text = mistral_client.complete(
        mistral_client.load_system_prompt(PROMPT_NAME),
        json.dumps({"cours": prices, "extraits_web": sources}, ensure_ascii=False, default=str),
        model=mistral_client.MODEL_LARGE,
        temperature=0.2,
    )
    value = {"analysis": text.strip(), "sources": [{"n": s["n"], "titre": s["titre"], "url": s["url"]} for s in sources], "generated_at": int(time.time())}
    if sources and filtered:  # ni sans source web, ni sur des sources non filtrées
        with _lock:
            _cache.update(at=time.time(), value=value, key=key)
    return value
