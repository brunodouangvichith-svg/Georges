from agents import energy_analysis, mistral_client, web_search


def test_generate_caches_and_numbers_sources(monkeypatch):
    energy_analysis._cache.update(at=0.0, value=None)
    calls = []
    monkeypatch.setattr(web_search, "search", lambda *a, **k: [{"titre": "t", "extrait": "e", "url": f"u{len(calls)}"}])
    monkeypatch.setattr(mistral_client, "complete", lambda *a, **k: calls.append(1) or " analyse ")
    out = energy_analysis.generate([])
    assert out["analysis"] == "analyse" and out["sources"][0]["n"] == 1
    energy_analysis.generate([])
    assert len(calls) == 1  # second appel servi par le cache
