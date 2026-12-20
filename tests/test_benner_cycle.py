import pytest

from agents.chat import _benner_context
from engine.benner_cycle import BUY_YEARS, PANIC_YEARS, SELL_YEARS, benner_status


def test_card_intervals_repeat_as_printed():
    def gaps(years):
        return [b - a for a, b in zip(years, years[1:])]

    assert gaps(PANIC_YEARS) == [18, 20, 16, 18, 20, 16, 18]
    assert gaps(SELL_YEARS) == ([9, 10, 8] * 5)[:14]
    assert gaps(BUY_YEARS) == [7, 11, 9] * 5


@pytest.mark.parametrize(
    ("year", "phase"),
    [(2023, "achat"), (2024, "hausse"), (2026, "vente"), (2027, "baisse"), (2032, "achat"), (1925, "hausse"), (1923, None), (2060, None)],
)
def test_phase(year, phase):
    assert benner_status(year)["phase"] == phase


def test_next_years_are_strictly_after():
    status = benner_status(2026)
    assert (status["next_buy_year"], status["next_sell_year"], status["next_panic_year"]) == (2032, 2034, 2035)
    assert benner_status(2059)["next_buy_year"] is None


def test_panic_year_flag():
    assert benner_status(2019)["is_panic_year"]
    assert not benner_status(2026)["is_panic_year"]


@pytest.mark.parametrize("question", ["Que dit le cycle de Benner ?", "le cycle de brenner", "Explain Benner's cycle"])
def test_chat_provides_the_cycle_when_named(question):
    assert _benner_context(question) is not None


@pytest.mark.parametrize("question", ["Quel est le cycle de l'acier ?", "Que penses-tu d'Airbus ?", "Acheter Brenntag ?"])
def test_chat_omits_the_cycle_otherwise(question):
    assert _benner_context(question) is None
