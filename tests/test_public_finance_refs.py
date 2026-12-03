from agents import strategic_report, web_search


def test_references_come_first_numbered_and_deduped(monkeypatch):
    ref_url = strategic_report.REFERENCES[0]["url"]
    monkeypatch.setattr(
        web_search, "search", lambda *a, **k: [{"titre": "dup", "extrait": "x", "url": ref_url}, {"titre": "new", "extrait": "y", "url": "https://x.test/a"}]
    )
    sources = strategic_report.fetch_web_sources()
    nums = [s["n"] for s in sources]
    assert nums == list(range(1, len(sources) + 1))
    assert sources[0]["fiabilite"] == "source officielle"
    assert sum(s["url"] == ref_url for s in sources) == 1  # pas de doublon avec un résultat web
    assert all(s["fiabilite"] for s in sources[: len(strategic_report.REFERENCES)])
