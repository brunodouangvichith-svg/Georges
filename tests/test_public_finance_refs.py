from agents import strategic_report, web_search
from agents.public_finance_refs import MAX_AGE_DAYS, REFERENCES, SAISI_LE, current_references


def test_references_come_first_numbered_and_deduped(monkeypatch):
    ref_url = REFERENCES[0]["url"]
    monkeypatch.setattr(
        web_search, "search", lambda *a, **k: [{"titre": "dup", "extrait": "x", "url": ref_url}, {"titre": "new", "extrait": "y", "url": "https://x.test/a"}]
    )
    sources = strategic_report.fetch_web_sources()
    nums = [s["n"] for s in sources]
    assert nums == list(range(1, len(sources) + 1))
    assert sources[0]["fiabilite"] == "source officielle"
    assert sum(s["url"] == ref_url for s in sources) == 1  # pas de doublon avec un résultat web
    assert all(s["fiabilite"] for s in sources[: len(REFERENCES)])


def test_references_are_flagged_when_entry_is_stale():
    fresh = current_references(SAISI_LE)
    stale = current_references(SAISI_LE + __import__("datetime").timedelta(days=MAX_AGE_DAYS + 1))
    assert fresh[0]["fiabilite"] == REFERENCES[0]["fiabilite"]
    assert all("peut-être périmé" in r["fiabilite"] for r in stale)
