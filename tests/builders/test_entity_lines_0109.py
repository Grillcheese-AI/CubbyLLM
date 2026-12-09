"""Order 0109 part 3: the entity line on planted store records -- BC years in the store's numbering, precision below a
year not said, two values in different years not said, a span across eras with both world ids, the `mul` label and
aliases, the French line, no date no era."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation" / "builders")]

import entity_lines_0109 as E  # noqa: E402

DAY, YEAR, CENTURY = 11, 9, 7
CAESAR = {"id": "Q1048", "names": [["en", 0, "Julius Caesar"], ["en", 1, "Divine Julius"], ["en", 2, "Roman general and dictator"],
                                   ["fr", 0, "Jules César"]],
          "times": [[569, "-0099-07-01T00:00:00Z", DAY, "wd:Q1985786"], [570, "-0043-03-13T00:00:00Z", DAY, "wd:Q1985786"]]}
ADAMS = {"id": "Q42", "names": [["en", 2, "British science fiction writer and humorist (1952–2001)"], ["mul", 0, "Douglas Adams"],
                                ["mul", 1, "Douglas N. Adams"], ["mul", 1, "Douglas Noel Adams"]],
         "times": [[569, "1952-03-11T00:00:00Z", DAY, None], [570, "2001-05-11T00:00:00Z", DAY, None]]}


def test_bc_years_follow_the_stores_numbering():
    assert E.line(CAESAR, "en") == ("Julius Caesar — Roman general and dictator · aka Divine Julius · "
                                    "reality:AncientClassical · 100 BC–44 BC")
    assert E.line(CAESAR, "fr") == "Jules César · reality:AncientClassical · 100 BC–44 BC"
    assert E._year("0000-01-01T00:00:00Z", YEAR) == -1


def test_the_mul_label_and_aliases_serve_both_languages():
    assert E.line(ADAMS, "en") == ("Douglas Adams — British science fiction writer and humorist (1952–2001) · "
                                   "aka Douglas N. Adams, Douglas Noel Adams · reality:Modern · 1952–2001")
    assert E.line(ADAMS, "fr") == "Douglas Adams · aka Douglas N. Adams, Douglas Noel Adams · reality:Modern · 1952–2001"
    assert E.doc(ADAMS).count("\n") == 1


def test_nothing_guessed():
    coarse = {"names": [["en", 0, "X"]], "times": [[569, "1500-01-01T00:00:00Z", CENTURY, None]]}
    split = {"names": [["en", 0, "Y"]], "times": [[569, "1500-01-01T00:00:00Z", YEAR, None], [569, "1501-01-01T00:00:00Z", YEAR, None]]}
    assert E.line(coarse, "en") == "X" and E.line(split, "en") == "Y"
    assert E.line({"names": [["de", 0, "Z"]]}, "en") is None


def test_a_span_across_eras_carries_both_and_the_next_group_serves():
    works = {"names": [["en", 0, "Firm"]], "times": [[571, "1790-01-01T00:00:00Z", YEAR, None], [576, "1820-01-01T00:00:00Z", YEAR, None]]}
    assert E.line(works, "en") == "Firm · reality:EarlyModern · reality:Modern · 1790–1820"
    event = {"names": [["en", 0, "Battle"]], "times": [[585, "1066-10-14T00:00:00Z", DAY, None]]}
    assert E.line(event, "en") == "Battle · reality:MiddleAges · 1066"
    aka = {"names": [["en", 0, "A"]] + [["en", 1, f"a{i}"] for i in range(7)]}
    assert E.line(aka, "en") == "A · aka a0, a1, a2, a3, a4"


def test_facts_named_by_label_after_the_era():
    import entity_facts_0109 as F
    E.LABELS.clear()
    E.LABELS.update({"Q169470": ("physicist", "physicien", None), "Q183": ("Germany", "Allemagne", None),
                     "Q5": ("human", "être humain", None)})
    ent = {"id": "Q937", "names": [["en", 0, "Albert Einstein"], ["fr", 0, "Albert Einstein"]],
           "times": [[569, "1879-03-14T00:00:00Z", 11, None], [570, "1955-04-18T00:00:00Z", 11, None]],
           "facts": [[31, "Q5"], [106, "Q169470"], [27, "Q183"], [27, "Q999"]]}
    en, fr = E.line(ent, "en"), E.line(ent, "fr")
    assert en.endswith("reality:Modern · 1879–1955 · occupation: physicist; citizenship: Germany")
    assert fr.endswith("occupation: physicien; nationalité: Allemagne")
    assert "human" not in en
    E.LABELS.clear()
