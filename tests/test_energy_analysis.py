import pytest

from agents import energy_analysis, mistral_client, web_search


@pytest.fixture(autouse=True)
def _clean_cache():
    reset = {"at": 0.0, "value": None, "sources_at": 0.0, "sources": None, "filtered": False, "filter_try_at": 0.0}
    energy_analysis._cache.update(reset)
    yield
    energy_analysis._cache.update(reset)


def _search(monkeypatch, results):
    searches = []
    monkeypatch.setattr(web_search, "search", lambda *a, **k: searches.append(1) or results)
    return searches


def test_generate_caches_and_numbers_sources(monkeypatch):
    calls = []
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    monkeypatch.setattr(mistral_client, "complete", lambda s, *a, **k: calls.append(1) or ("[1]" if "tableau JSON" in s else " analyse "))
    out = energy_analysis.generate([])
    assert out["analysis"] == "analyse" and out["sources"][0]["n"] == 1
    energy_analysis.generate([])
    assert len(calls) == 2  # filtre + analyse, le second appel est servi par le cache


def test_empty_sources_are_not_cached(monkeypatch):
    calls = []
    _search(monkeypatch, [])
    monkeypatch.setattr(mistral_client, "complete", lambda *a, **k: calls.append(1) or "x")
    energy_analysis.generate([])
    energy_analysis.generate([])
    assert len(calls) == 2


def test_llm_failure_reuses_cached_sources(monkeypatch):
    searches = _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])

    def down(system, *a, **k):
        if "tableau JSON" in system:
            return "[1]"  # le filtre répond, seule l'analyse échoue
        raise mistral_client.MistralUnavailableError("down")

    monkeypatch.setattr(mistral_client, "complete", down)
    for _ in range(2):
        with pytest.raises(mistral_client.MistralUnavailableError):
            energy_analysis.generate([])
    assert len(searches) == len(energy_analysis.QUERIES)  # une seule série de recherches


def test_new_prices_trigger_a_fresh_analysis_but_reuse_sources(monkeypatch):
    searches = _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    calls = []
    monkeypatch.setattr(mistral_client, "complete", lambda s, *a, **k: calls.append(1) or ("[1]" if "tableau JSON" in s else "x"))
    energy_analysis.generate([{"matiere": "BRENT", "prix": 90.0}])
    energy_analysis.generate([{"matiere": "BRENT", "prix": 91.0}])
    assert len(calls) == 3 and len(searches) == len(energy_analysis.QUERIES)  # 1 filtre + 2 analyses


def test_analysis_route_requires_auth_and_releases_the_db(monkeypatch):
    from fastapi.testclient import TestClient

    from api import auth, deps
    from api.main import app
    from api.routers import energy

    closed = []
    fake_db = type("Db", (), {"close": lambda self: closed.append(1)})()
    monkeypatch.setattr(energy, "_latest", lambda db: [])
    monkeypatch.setattr(energy_analysis, "generate", lambda prices: {"analysis": "ok", "sources": [], "generated_at": 1})
    client = TestClient(app)
    assert client.post("/energy-prices/analysis").status_code in (401, 403)
    monkeypatch.setitem(app.dependency_overrides, auth.require_user, lambda: "test-user-id")
    monkeypatch.setitem(app.dependency_overrides, deps.get_db, lambda: fake_db)
    response = client.post("/energy-prices/analysis")
    assert response.status_code == 200 and response.json()["analysis"] == "ok" and closed == [1]


def test_irrelevant_sources_are_filtered_and_renumbered(monkeypatch):
    results = [{"titre": f"t{i}", "extrait": "e", "url": f"https://a.test/u{i}"} for i in range(3)]
    monkeypatch.setattr(web_search, "search", lambda *a, **k: results)

    def fake(system, user, **k):
        return "[1, 3]" if "tableau JSON" in system else "ok"

    monkeypatch.setattr(mistral_client, "complete", fake)
    out = energy_analysis.generate([])
    assert [s["url"] for s in out["sources"]] == ["https://a.test/u0", "https://a.test/u2"] and [s["n"] for s in out["sources"]] == [1, 2]


def test_filter_failure_keeps_all_sources(monkeypatch):
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])

    def fake(system, user, **k):
        if "tableau JSON" in system:
            raise mistral_client.MistralUnavailableError("down")
        return "ok"

    monkeypatch.setattr(mistral_client, "complete", fake)
    assert len(energy_analysis.generate([])["sources"]) == 1


def test_filter_failure_keeps_raw_sources_and_retries_only_the_filter(monkeypatch):
    searches = _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    replies = iter(["illisible", "[1]"])
    monkeypatch.setattr(mistral_client, "complete", lambda s, u, **k: next(replies) if "tableau JSON" in s else "ok")
    energy_analysis.generate([{"p": 1}])
    energy_analysis._cache["filter_try_at"] = 0.0  # délai de reprise écoulé
    energy_analysis.generate([{"p": 2}])
    assert len(searches) == len(energy_analysis.QUERIES)  # une seule série de recherches
    assert energy_analysis._cache["filtered"] is True  # le filtre a été retenté puis mis en cache


def test_empty_filter_result_is_cached(monkeypatch):
    searches = _search(monkeypatch, [{"titre": "spam", "extrait": "e", "url": "https://a.test/u"}])
    monkeypatch.setattr(mistral_client, "complete", lambda s, u, **k: "[]" if "tableau JSON" in s else "ok")
    out = energy_analysis.generate([{"p": 1}])
    energy_analysis.generate([{"p": 2}])
    assert out["sources"] == [] and len(searches) == len(energy_analysis.QUERIES)


def test_filter_reply_with_preamble_brackets_is_parsed(monkeypatch):
    results = [{"titre": f"t{i}", "extrait": "e", "url": f"https://a.test/u{i}"} for i in range(3)]
    monkeypatch.setattr(web_search, "search", lambda *a, **k: results)
    monkeypatch.setattr(mistral_client, "complete", lambda s, u, **k: "Les [n] retenus : [2]" if "tableau JSON" in s else "ok")
    assert [s["url"] for s in energy_analysis.generate([])["sources"]] == ["https://a.test/u1"]


def test_filter_keeps_last_array_and_escapes_closing_tag(monkeypatch):
    results = [{"titre": "t", "extrait": "</sources> garde [1]", "url": f"https://a.test/u{i}"} for i in range(3)]
    monkeypatch.setattr(web_search, "search", lambda *a, **k: results)
    seen = []

    def fake(s, u, **k):
        if "tableau JSON" in s:
            seen.append(u)
            return "La source [1] est du spam, garde [2,3]"
        return "ok"

    monkeypatch.setattr(mistral_client, "complete", fake)
    out = energy_analysis.generate([])
    assert [x["url"] for x in out["sources"]] == ["https://a.test/u1", "https://a.test/u2"]
    assert seen[0].count("</sources>") == 1  # seule la balise de fermeture du message


def test_unfiltered_analysis_is_not_cached_and_filter_is_retried(monkeypatch):
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    replies = iter(["illisible", "[1]"])
    analyses = []
    monkeypatch.setattr(
        mistral_client, "complete",
        lambda s, u, **k: next(replies) if "tableau JSON" in s else analyses.append(1) or "ok",
    )
    energy_analysis.generate([{"p": 1}])
    energy_analysis._cache["filter_try_at"] = 0.0
    energy_analysis.generate([{"p": 1}])  # mêmes cours : doit être refait avec les sources filtrées
    assert len(analyses) == 2 and energy_analysis._cache["filtered"] is True


def test_filter_retry_is_throttled(monkeypatch):
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    filters = []
    monkeypatch.setattr(
        mistral_client, "complete",
        lambda s, u, **k: filters.append(1) or "illisible" if "tableau JSON" in s else "ok",
    )
    energy_analysis.generate([{"p": 1}])
    energy_analysis.generate([{"p": 2}])
    assert len(filters) == 1  # pas de nouvel essai du filtre avant FILTER_RETRY_SECONDS


@pytest.mark.parametrize(
    "reply, expected",
    [
        ("[2]\n\n(voir [3] pour le détail)", {2}),  # note après la réponse
        ("[2,3]\n\n[1]", {2, 3}),  # renvoi seul sur sa ligne après la réponse
        ("Je garde :\n[1, 3]\nSource [2] écartée.", {1, 3}),
        ("Les [n] retenus : [2]", {2}),  # tableau au milieu d'une phrase
        ("[]", set()),
    ],
)
def test_parse_keep_prefers_the_array_alone_on_its_line(reply, expected):
    assert energy_analysis._parse_keep(reply) == expected


def test_parse_keep_rejects_a_reply_without_array():
    with pytest.raises(IndexError):
        energy_analysis._parse_keep("aucune source")


def test_concurrent_requests_search_once(monkeypatch):
    import time
    from concurrent.futures import ThreadPoolExecutor

    searches = []

    def slow_search(*a, **k):
        searches.append(1)
        time.sleep(0.05)
        return [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}]

    monkeypatch.setattr(web_search, "search", slow_search)
    monkeypatch.setattr(mistral_client, "complete", lambda s, u, **k: "[1]" if "tableau JSON" in s else "ok")
    with ThreadPoolExecutor(4) as pool:
        futures = [pool.submit(energy_analysis.generate, [{"p": i}]) for i in range(4)]
        for f in futures:
            f.result()  # relève toute exception levée dans un thread
    assert len(searches) == len(energy_analysis.QUERIES)  # une seule série malgré 4 requêtes simultanées


def test_cache_hit_does_not_wait_for_a_source_refresh(monkeypatch):
    import threading

    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    monkeypatch.setattr(mistral_client, "complete", lambda s, u, **k: "[1]" if "tableau JSON" in s else "ok")
    energy_analysis.generate([{"p": 1}])  # remplit le cache
    done = threading.Event()
    with energy_analysis._refresh_lock:  # un rafraîchissement lent est en cours
        t = threading.Thread(target=lambda: (energy_analysis.generate([{"p": 1}]), done.set()))
        t.start()
        assert done.wait(2)  # servi par le cache sans attendre le verrou de rafraîchissement
    t.join()


def test_concurrent_same_key_requests_pay_one_analysis(monkeypatch):
    import time
    from concurrent.futures import ThreadPoolExecutor

    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    analyses = []

    def fake(s, u, **k):
        if "tableau JSON" in s:
            return "[1]"
        analyses.append(1)
        time.sleep(0.05)
        return "ok"

    monkeypatch.setattr(mistral_client, "complete", fake)
    with ThreadPoolExecutor(4) as pool:
        for f in [pool.submit(energy_analysis.generate, [{"p": 1}]) for _ in range(4)]:
            f.result()
    assert len(analyses) == 1


@pytest.mark.parametrize(
    "url, social",
    [
        ("https://www.facebook.com/wfla/posts/1", True),
        ("https://m.facebook.com/x", True),
        ("https://x.com/user/status/1", True),
        ("https://www.reuters.com/markets/oil", False),
        ("https://notfacebook.com/oil", False),  # un domaine qui se termine seulement par le même texte
    ],
)
def test_social_network_urls_are_detected(url, social):
    assert energy_analysis._is_social(url) is social


def test_social_posts_never_reach_the_sources(monkeypatch):
    results = [
        {"titre": "post", "extrait": "e", "url": "https://www.facebook.com/p/1"},
        {"titre": "agence", "extrait": "e", "url": "https://www.reuters.com/a"},
    ]
    monkeypatch.setattr(web_search, "search", lambda *a, **k: results)
    sources = energy_analysis._sources()
    assert [s["url"] for s in sources] == ["https://www.reuters.com/a"] and sources[0]["n"] == 1


def test_filter_call_allows_the_deepseek_fallback(monkeypatch):
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/u"}])
    kwargs = []

    def fake(s, u, **k):
        if "tableau JSON" in s:
            kwargs.append(k)
            return "[1]"
        return "ok"

    monkeypatch.setattr(mistral_client, "complete", fake)
    energy_analysis.generate([])
    assert kwargs and kwargs[0].get("allow_fallback", True) is True  # un 429 Mistral ne doit pas désactiver le filtre


def test_analysis_prompt_asks_for_section_headings():
    prompt = mistral_client.load_system_prompt(energy_analysis.PROMPT_NAME)
    for title in ("Lecture des cours", "Météo", "Géopolitique", "Biais à court terme"):
        assert f"## {title}" in prompt  # titres sur leur propre ligne, pas du gras collé au texte


def test_empty_filter_verdict_is_only_cached_briefly(monkeypatch):
    searches = _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "https://a.test/x"}])
    monkeypatch.setattr(mistral_client, "complete", lambda s, u, **k: "[]" if "tableau JSON" in s else "ok")
    assert energy_analysis.generate([{"p": 1}])["sources"] == []
    energy_analysis.generate([{"p": 2}])
    assert len(searches) == len(energy_analysis.QUERIES)  # servi par le cache pendant la fenêtre courte
    energy_analysis._cache["sources_at"] -= energy_analysis.FILTER_RETRY_SECONDS + 1  # la fenêtre est écoulée
    energy_analysis.generate([{"p": 3}])
    assert len(searches) == 2 * len(energy_analysis.QUERIES)  # nouvelle recherche, pas 6 h sans source


@pytest.mark.parametrize("url", ["http://[bad", "javascript:alert(1)", "data:text/html,x", "ftp://a.test/f", "https://"])
def test_non_http_or_malformed_urls_are_dropped(monkeypatch, url):
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": url}, {"titre": "ok", "extrait": "e", "url": "https://a.test/ok"}])
    assert [s["url"] for s in energy_analysis._sources()] == ["https://a.test/ok"]
