"""Order 0186 item 1: the whole name and the cut seed, from the shapes 0186's count found (no set row is copied here:
every name below is made up).

- `CB_WHOLE_SEED=1`: the served arm's name runs (`slots.NameIndex.spans`, with the subject placement off) are read
  whole across an initial, a lowercase part before a hyphen, an elided particle, an accented capital, a run of
  particles, a comma before an ordinal title or a suffix, and a bracketed qualifier; the whole run wins over the
  index's shorter names inside it. The placement's road (`CB_PLACE_SUBJECT=1`) is not changed.
- `CB_CUT_SEED_REFUSES=1`: a plan whose seed is a shorter run of a name's words in the question is refused,
  `seed_cut_from_name`, whatever made the cut; nothing is walked or fetched.
- `rec["fetched_for"]`: on every certified row, flag or no flag, the item each value was read for.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import whole_seed as W  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from cubbyllm.reasoning.slots import NameIndex  # noqa: E402
from test_ask import FakeEmitter  # noqa: E402
from test_place_relation_loop import exact_vm  # noqa: E402
from test_search_learn import LookupStore  # noqa: E402

from ask import AskLoop  # noqa: E402

FLAGS = ("CB_WHOLE_SEED", "CB_CUT_SEED_REFUSES", "CB_PLACE_SUBJECT", "CB_FIRST_ASK", "CB_FACT_ITEMS",
         "CB_PLACE_RELATION", "CB_STATEMENT_TIME")


@pytest.fixture(autouse=True)
def _flags(monkeypatch):
    for f in FLAGS:
        monkeypatch.setenv(f, "0")


# the shapes of 0186's count, on made-up names: (question, a cut seed, the whole name)
CUTS = [
    ("When did Ann Q. Marlow die?", "marlow", "Ann Q. Marlow"),                         # one initial
    ("When was R. T. Venholt born?", "t", "R. T. Venholt"),                             # two initials
    ("When was J.A. Venholt born?", "venholt", "J.A. Venholt"),                         # initials without a space
    ("When was A. J. Venholt born?", "j venholt", "A. J. Venholt"),                     # "A." is an initial, not "a"
    ("When did Omar al-Farid Nasreth die?", "farid", "Omar al-Farid Nasreth"),          # a lowercase part, hyphened
    ("When was Sir Tom Halbrook, 4th Baronet born?", "baronet", "Sir Tom Halbrook, 4th Baronet"),   # ordinal title
    ("When was Bob Halbrook, Sr. born?", "bob halbrook", "Bob Halbrook, Sr."),          # a suffix after a comma
    ("Quand est né Aram d'Orvic ?", "orvic", "Aram d'Orvic"),                           # an elided particle
    ("Quand est né Jacques Étienne de Varenhol ?", "varenhol", "Jacques Étienne de Varenhol"),   # an accented capital
    ("Quand est née Lise de la Varenhol ?", "lise", "Lise de la Varenhol"),             # two particles
    ("Quand est né Paul Varenhol (sculpteur) ?", "paul varenhol", "Paul Varenhol (sculpteur)"),   # a qualifier
    ("Where was Ged Holtby born?", "holtby", "Ged Holtby"),                             # plain: the last word kept
    ("Where was Ged Holtby born?", "ged", "Ged Holtby"),                                # plain: the first word kept
    ("When was Ann Q. Marlow's birth?", "marlow", "Ann Q. Marlow"),                     # a possessive
]


@pytest.mark.parametrize("q,seed,whole", CUTS)
def test_a_seed_shorter_than_the_name_is_cut(q, seed, whole):
    assert W.cut(q, seed) == whole


@pytest.mark.parametrize("q,seed", [
    ("When did Ann Q. Marlow die?", "ann q. marlow"),                # the whole name
    ("When did Ann Q. Marlow die?", "Ann Q Marlow"),                 # the fold: case and punctuation
    ("Quand Ged Holtby est-il né ?", "ged holtby"),                  # a French frame word is not the name's
    ("Where was Ged Holtby born?", "ged holtby"),
    ("when did ann q. marlow die", "marlow"),                        # no capitalised run: nothing to compare
    ("When did Ann Q. Marlow die?", "date of death"),                # not inside any name
    ("Is Holtby the same as Ged Holtby?", "holtby"),                 # a run of its own, whole
    ("Quand est né Jacques Étienne de Varenhol ?", "jacques etienne de varenhol"),   # accents folded
])
def test_a_whole_seed_or_one_outside_every_name_is_not_cut(q, seed):
    assert W.cut(q, seed) is None


def test_the_fold_is_written_down():
    assert W.fold("Jacques  Étienne, d'Orvic's") == "jacques etienne d orvic s"


def _spans(q, names=("marlow", "baronet", "farid", "t")):
    return [t for t, _, _ in NameIndex(list(names)).spans(q)]


@pytest.mark.parametrize("q,whole", [(q, w) for q, s, w in CUTS if "?" in q and q.startswith(("When", "Where"))])
def test_on_the_served_runs_keep_the_whole_name(q, whole, monkeypatch):
    monkeypatch.setenv("CB_WHOLE_SEED", "1")
    monkeypatch.setenv("CB_FIRST_ASK", "1")                     # the served arm's: the possessive off the run
    assert whole in _spans(q)


def test_off_the_served_runs_are_todays():
    assert _spans("When did Ann Q. Marlow die?") == ["Ann Q", "Marlow"]
    assert _spans("When was Sir Tom Halbrook, 4th Baronet born?") == ["Sir Tom Halbrook", "Baronet"]


def test_on_the_whole_run_wins_over_the_index_names_inside_it_without_the_first_ask_flag(monkeypatch):
    monkeypatch.setenv("CB_WHOLE_SEED", "1")
    assert _spans("When did Ann Q. Marlow die?") == ["Ann Q. Marlow"]
    assert _spans("When did Omar al-Farid Nasreth die?") == ["Omar al-Farid Nasreth"]


def test_the_placements_road_is_not_changed(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    q = "When did Ann Q. Marlow die?"
    before = NameIndex(["marlow"]).spans(q)
    monkeypatch.setenv("CB_WHOLE_SEED", "1")
    assert NameIndex(["marlow"]).spans(q) == before


class Src:
    """A source that resolves one item per name, as the live one does (`last["qid"]`)."""
    name = "wikidata"

    def __init__(self, facts, qids):
        self.by, self.qids, self.asked, self.last = facts, qids, [], {}

    def facts(self, entity, relations=None, via=None):
        self.asked.append(entity)
        self.last = {"qid": self.qids.get(normalize(entity))}
        return list(self.by.get(normalize(entity), []))


MARLOW_Q = "What was the date of death of Ann Q. Marlow?"   # the shape the 4 certified cuts were asked in
OTHER = "2013-02-16 is the date of death of marlow"            # another item's fact, under the cut name


def _loop(seed, src, world=()):
    return AskLoop(FakeEmitter({MARLOW_Q: (seed, ["date of death"])}), world=LookupStore(list(world)), source=src,
                   lexicon=False, run_fn=exact_vm(), everyday=False)


def test_off_a_cut_seed_is_walked_and_certified_as_today():
    src = Src({"marlow": [OTHER]}, {"marlow": "Q9001"})
    rec = _loop("marlow", src).ask(MARLOW_Q)
    assert rec["verified"] and src.asked == ["marlow"]


def test_on_a_cut_seed_certifies_nothing_and_fetches_nothing(monkeypatch):
    monkeypatch.setenv("CB_CUT_SEED_REFUSES", "1")
    src = Src({"marlow": [OTHER]}, {"marlow": "Q9001"})
    rec = _loop("marlow", src).ask(MARLOW_Q)
    assert not rec["verified"] and rec["answer"] is None and rec["reason"] == "seed_cut_from_name"
    assert rec["seed"] == "marlow" and rec["seed_whole"] == "Ann Q. Marlow" and src.asked == []


def test_on_the_whole_seed_is_walked(monkeypatch):
    monkeypatch.setenv("CB_CUT_SEED_REFUSES", "1")
    src = Src({"ann q marlow": ["2004-09-23 is the date of death of ann q marlow"]}, {"ann q marlow": "Q42"})
    rec = _loop("ann q marlow", src).ask(MARLOW_Q)
    assert rec["verified"] and rec["reason"] is None and "seed_whole" not in rec


def test_every_certified_row_says_which_item_its_value_was_read_for_flags_off():
    src = Src({"marlow": [OTHER]}, {"marlow": "Q9001"})
    rec = _loop("marlow", src).ask(MARLOW_Q)
    assert rec["verified"] and rec["fetched_for"] == {"subject": "marlow", "items": ["Q9001"], "how": "fetch"}


def test_a_value_the_store_held_names_no_item_it_was_not_recorded_with():
    src = Src({}, {})
    rec = _loop("marlow", src, world=[OTHER]).ask(MARLOW_Q)
    assert rec["verified"] and rec["fetched_for"] == {"subject": "marlow", "items": [], "how": None}


def test_a_refused_row_carries_no_fetched_for():
    src = Src({}, {})
    rec = _loop("marlow", src).ask(MARLOW_Q)
    assert not rec["verified"] and "fetched_for" not in rec


def test_the_record_read_by_id_names_its_item():
    from cubbyllm.reasoning import fetched_for as F
    rec = {"verified": True, "id_read": {"qid": "Q42", "pid": "P570"}}
    assert F.record(None, rec, None) == {"fetched_for": {"subject": None, "items": ["Q42"], "how": "id_read"}}


def test_the_sleep_cycle_files_the_new_reason():
    from cubbyllm.reasoning.sleep import ROUTES
    assert ROUTES["seed_cut_from_name"][0] == "entity_resolution"
