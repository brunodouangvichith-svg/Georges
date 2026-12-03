import pytest

from agents import energy_analysis, mistral_client, web_search


@pytest.fixture(autouse=True)
def _clean_cache():
    reset = {"at": 0.0, "value": None, "sources_at": 0.0, "sources": None}
    energy_analysis._cache.update(reset)
    yield
    energy_analysis._cache.update(reset)


def _search(monkeypatch, results):
    searches = []
    monkeypatch.setattr(web_search, "search", lambda *a, **k: searches.append(1) or results)
    return searches


def test_generate_caches_and_numbers_sources(monkeypatch):
    calls = []
    _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "u"}])
    monkeypatch.setattr(mistral_client, "complete", lambda *a, **k: calls.append(1) or " analyse ")
    out = energy_analysis.generate([])
    assert out["analysis"] == "analyse" and out["sources"][0]["n"] == 1
    energy_analysis.generate([])
    assert len(calls) == 1  # second appel servi par le cache


def test_empty_sources_are_not_cached(monkeypatch):
    calls = []
    _search(monkeypatch, [])
    monkeypatch.setattr(mistral_client, "complete", lambda *a, **k: calls.append(1) or "x")
    energy_analysis.generate([])
    energy_analysis.generate([])
    assert len(calls) == 2


def test_llm_failure_reuses_cached_sources(monkeypatch):
    searches = _search(monkeypatch, [{"titre": "t", "extrait": "e", "url": "u"}])

    def down(*a, **k):
        raise mistral_client.MistralUnavailableError("down")

    monkeypatch.setattr(mistral_client, "complete", down)
    for _ in range(2):
        with pytest.raises(mistral_client.MistralUnavailableError):
            energy_analysis.generate([])
    assert len(searches) == len(energy_analysis.QUERIES)  # une seule série de recherches
