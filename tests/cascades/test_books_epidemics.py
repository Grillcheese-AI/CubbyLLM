"""Order 0134, step 1h (beside only): the books' epidemic reader takes a word with a dated year, never a figure
of speech, a page number or a count, and a region only when named."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))

import books_epidemics_0134 as B  # noqa: E402

REG = ["North China", "Iran", "Western Europe"]


def test_word_with_a_dated_year():
    assert B.mentions("The plague struck Iran in 1347. Nothing else.", REG) == [("plague", 1347, "Iran")]
    assert B.mentions("La peste arriva en 1720 à Marseille.", REG) == [("peste", 1720, None)]
    assert B.mentions("An epidemic of smallpox came during 1520.", REG)[0][:2] == ("epidemic", 1520)


def test_figurative_and_undated_are_not_read():
    assert B.mentions("The king was plagued by debts in 1520.", REG) == []
    assert B.mentions("A plague of locusts in 1520 ruined the crop.", REG) == []
    assert B.mentions("The plague was terrible.", REG) == []


def test_counts_and_pages_are_not_years():
    assert B.mentions("Cholera killed 1500 people.", REG) == []
    assert B.mentions("Cholera, see page 1832.", REG) == []
    assert B.mentions("Cholera in 1,500 villages.", REG) == []
    assert B.mentions("Cholera reached Iran in 1831.", REG) == [("cholera", 1831, "Iran")]


def test_years_outside_the_eras_are_not_read():
    assert B.mentions("The plague of Athens in 430 BC.", REG) == []
