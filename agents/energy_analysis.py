"""Analyse du marché de l'énergie (page « Marché d'énergie ») : cours en base
+ actualités web (météo, conflits régionaux) résumés par le LLM de George,
même chaîne que `agents/strategic_report.py` (Tavily + Mistral)."""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from urllib.parse import urlparse

from agents import mistral_client, web_search
from agents.web_search import WebSearchUnavailableError

logger = logging.getLogger(__name__)

PROMPT_NAME = "energy_analysis_system.txt"
FILTER_PROMPT_NAME = "energy_sources_filter_system.txt"
FILTER_RETRY_SECONDS = 300  # après un échec du filtre : pas de nouvel essai avant 5 min (évite de doubler la latence en panne Mistral)
CACHE_SECONDS = 6 * 3600  # protège le quota Tavily/Mistral : 5 recherches par génération
QUERIES = (
    ("Météo (gaz)", "natural gas prices weather forecast heating demand cold winter Europe US storage"),
    ("Météo (pétrole)", "hurricane tropical storm Gulf of Mexico oil production refineries crude prices weather"),
    ("Moyen-Orient", "Middle East conflict Iran Saudi Arabia Strait of Hormuz oil supply"),
    ("Eurasie / Russie / Europe", "Russia Ukraine sanctions gas pipeline Europe energy supply"),
    ("Chine / États-Unis", "China oil demand imports US shale production OPEC+ crude prices"),
)
RESULTS_PER_QUERY = 3
NEWS_DAYS = 7
# Publications de réseaux sociaux : jamais une source pour un desk énergie, écartées avant le filtre LLM.
SOCIAL_HOSTS = ("facebook.com", "fb.com", "x.com", "twitter.com", "instagram.com", "tiktok.com", "threads.net", "linkedin.com", "reddit.com")


def _host(url: str) -> str | None:
    """Nom d'hôte d'une URL http(s) bien formée, sinon `None` (URL mal formée, `javascript:`, `data:`…)."""
    try:
        parsed = urlparse(url)
        return (parsed.hostname or "").lower() if parsed.scheme in ("http", "https") and parsed.hostname else None
    except ValueError:
        return None


def _is_social(url: str) -> bool:
    host = _host(url) or ""
    return any(host == h or host.endswith("." + h) for h in SOCIAL_HOSTS)

_cache: dict = {"at": 0.0, "value": None, "key": None, "sources_at": 0.0, "sources": None, "filtered": False, "filter_try_at": 0.0}


# FastAPI exécute les routes sync dans un pool de threads.
_lock = threading.Lock()  # accès très courts à `_cache` (lecture / écriture), jamais pendant un appel réseau
_generate_lock = threading.Lock()  # une seule analyse à la fois : la requête suivante relit le cache au lieu de payer un second appel Large
_refresh_lock = threading.Lock()  # sérialise le rafraîchissement des sources (recherches + filtre)


def _sources() -> list[dict]:
    out, seen = [], set()
    for theme, query in QUERIES:
        try:
            results = web_search.search(query, max_results=RESULTS_PER_QUERY, days=NEWS_DAYS)
        except WebSearchUnavailableError as exc:
            logger.warning("Recherche énergie « %s » indisponible : %s", theme, exc)
            continue
        for r in results:
            if r["url"] and r["url"] not in seen and _host(r["url"]) and not _is_social(r["url"]):
                seen.add(r["url"])
                out.append({"n": len(out) + 1, "theme": theme, "titre": r["titre"], "url": r["url"], "extrait": r["extrait"][:500]})
    return out


_ARRAY = r"\[[\d,\s]*\]"


def _parse_keep(raw: str) -> set[int]:
    """Numéros retenus. La réponse attendue est un tableau seul sur sa ligne : on prend le
    premier (une note ou un renvoi « [1] » après la réponse ne la remplace pas) ; sinon
    (tableau au milieu d'une phrase) le dernier tableau du texte. Lève IndexError/ValueError."""
    alone = re.findall(rf"^\s*{_ARRAY}\s*$", raw, re.M)
    candidate = alone[0] if alone else re.findall(_ARRAY, raw)[-1]
    return {int(n) for n in json.loads(candidate)}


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
        )
        keep = _parse_keep(raw)
    except (mistral_client.MistralUnavailableError, IndexError, ValueError, TypeError):
        logger.warning("Contrôle de pertinence des sources énergie indisponible : sources brutes, sans cache")
        return None
    kept = [s | {"n": i} for i, s in enumerate((s for s in sources if s["n"] in keep), 1)]
    logger.info("Sources énergie pertinentes : %d/%d", len(kept), len(sources))
    return kept


def _cached_sources() -> tuple[list[dict], bool]:
    """Sources gardées séparément : un échec Mistral ne refait pas les recherches Tavily.
    Pas de cache si Tavily ne renvoie rien (panne, quota). Si le filtre échoue, les sources
    brutes sont gardées (`filtered=False`) et seul le filtre est retenté, après FILTER_RETRY_SECONDS.
    Un filtre qui ne garde rien n'est mis en cache que FILTER_RETRY_SECONDS (sinon chaque clic refait les recherches, mais une erreur du modèle ne cache pas 6 h sans source).
    Renvoie `(sources, filtrées)`. `_refresh_lock` sérialise les rafraîchissements : le second
    attend puis lit le cache au lieu de relancer les recherches Tavily. `_lock` reste libre pendant
    les appels réseau, donc une requête servie par le cache n'attend jamais un rafraîchissement."""
    with _refresh_lock:
        with _lock:
            sources, filtered = _cache["sources"], _cache["filtered"]
            fresh = sources is not None and time.time() - _cache["sources_at"] < CACHE_SECONDS
            throttled = time.time() - _cache["filter_try_at"] < FILTER_RETRY_SECONDS
            sources_at = _cache["sources_at"]
        if fresh and (filtered or throttled):
            return sources, filtered
        raw = sources if fresh else _sources()
        if not raw:
            return raw, False
        kept = _filter_relevant(raw)
        result = raw if kept is None else kept
        stamp = sources_at if fresh else time.time()
        if kept == []:  # verdict « rien de pertinent » : peut être une erreur du modèle, on ne le garde que FILTER_RETRY_SECONDS
            stamp = time.time() - CACHE_SECONDS + FILTER_RETRY_SECONDS
        with _lock:
            _cache.update(sources=result, filtered=kept is not None, sources_at=stamp, filter_try_at=time.time())
        return result, kept is not None


def _cached_value(key: str) -> dict | None:
    with _lock:
        if _cache["value"] and _cache["key"] == key and time.time() - _cache["at"] < CACHE_SECONDS:
            return _cache["value"]
    return None


def generate(prices: list[dict]) -> dict:
    """`{"analysis": markdown, "sources": [...], "generated_at": epoch}`.
    Lève `MistralUnavailableError` (503 via le handler dédié de `api/main.py`)."""
    # Clé = les cours : après l'import quotidien, l'analyse est refaite (les sources restent en cache).
    key = json.dumps(prices, sort_keys=True, default=str)
    hit = _cached_value(key)
    if hit:
        return hit
    with _generate_lock:
        hit = _cached_value(key)  # une requête concurrente a pu générer cette analyse pendant l'attente
        if hit:
            return hit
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
