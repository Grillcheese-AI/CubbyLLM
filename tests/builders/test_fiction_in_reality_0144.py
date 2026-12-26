"""Order 0144's check for fictional entities in the reality shards: the character classes by subclass of (a cycle
ends), an item's kind from its P31 classes, the counts, the dev facts' groups as the build takes them, the sitelinks."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation" / "builders")]

import fiction_in_reality_0144 as F  # noqa: E402

UP = {"Qhuman_f": ["Q95074"], "Qplace_f": ["Q14897293"], "Qloop1": ["Qloop2"], "Qloop2": ["Qloop1"],
      "Qsub": ["Qhuman_f"], "Q95074": ["Q14897293"]}


def test_a_class_is_a_character_class_when_it_reaches_fictional_character():
    fictional = {"Qhuman_f", "Qplace_f", "Qloop1", "Qloop2", "Qsub", "Q95074", "Q14897293"}
    got = F.character_classes(lambda q: UP.get(q, []), fictional)
    assert got == {"Qhuman_f", "Qsub", "Q95074"}


def test_an_items_kind_comes_from_its_classes_and_the_counts_add_up():
    kinds = F.classify({"Q1": ["Q5"], "Q2": ["Qsub", "Q5"], "Q3": ["Qplace_f"], "Q4": None},
                       {"Qsub", "Qplace_f"}, {"Qsub"})
    assert kinds == {"Q2": "character", "Q3": "fictional"}
    assert F.tally(["Q1", "Q2", "Q3", "Q4"], kinds) == {"entities": 4, "fictional": 2, "of_which_characters": 1}


def test_the_dev_groups_follow_the_draw_among_entities_with_facts(monkeypatch):
    import dev_facts_0144 as D
    monkeypatch.setattr(D, "N_ENT", 3)
    monkeypatch.setattr(D, "N_SHOWN", 2)
    rows = [{"q": q} for q in ("Q5", "Q1", "Q2", "Q4")]
    g = F.dev_groups(rows, ["Q1", "Q9", "Q2", "Q4", "Q5"])
    assert g == {"tiers_and_never": ["Q1", "Q2", "Q4"], "shown": ["Q1", "Q2"], "never": ["Q4"], "tail": ["Q5"]}


def test_an_english_or_french_page_counts_and_no_other():
    assert F.en_or_fr([["https://fr.wikipedia.org/", "Orgueil et Préjugés"]])
    assert not F.en_or_fr([["https://de.wikipedia.org/", "Stolz"]]) and not F.en_or_fr([]) and not F.en_or_fr(None)


def test_the_pool_says_how_many_items_the_store_holds():
    got = F.tally(["Q1", "Q2", "Q3"], {"Q2": "fictional"}, known={"Q1", "Q2"})
    assert got == {"entities": 3, "in_store": 2, "fictional": 1, "of_which_characters": 0}
