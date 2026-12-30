"""Order 0162 (CB_FIRST_ASK=1): the split keeps to the placed relation and to the table's whole name; the siblings
lever never leaves the placed property; the possessive leaves the seed. Off, each is as before (pinned here)."""
import pytest

from cubbyllm.reasoning import first_ask as FA
from cubbyllm.reasoning import place_relation as PR
from cubbyllm.reasoning.learn import resolve_siblings
from cubbyllm.reasoning.plan_verify import StoreRelations, split_tail
from cubbyllm.reasoning.planner import QuestionPlan, normalize
from cubbyllm.reasoning.slots import NameIndex

TABLE = {"properties": {
    "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}, "aliases": {"en": ["birth date", "born on"]}},
    "P570": {"label": {"en": "date of death", "fr": "date de décès"}, "aliases": {"en": ["death date"]}},
    "P19": {"label": {"en": "place of birth", "fr": "lieu de naissance"}, "aliases": {"en": ["birthplace"]}},
    "P20": {"label": {"en": "place of death", "fr": "lieu de décès"}, "aliases": {"en": ["deathplace"]}},
    "P585": {"label": {"en": "point in time"}, "aliases": {"en": ["date", "occurred on", "time"]}},
    "P276": {"label": {"en": "location"}, "aliases": {"en": ["place", "venue"]}}}}
# a fresh store: it holds "date", "occurred on" and "place", and no date or place of birth or death yet
FRESH = StoreRelations(["1066 is the date of Hastings", "1066 is the occurred on of Hastings",
                        "Sussex is the place of Hastings"])      # a fact's relation is cut at its last " of "


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setattr(PR, "_TABLE", PR.load(TABLE))
    FA.PIN.set(None)
    yield
    FA.PIN.set(None)


class Table:
    """The property table as a resolver (`relations`, `wordings`), from TABLE."""
    def relations(self, w):
        t = PR.load(TABLE)
        return sorted({t["label"][p] for p in PR.named(w, t)})

    def wordings(self, label):
        t = PR.load(TABLE)
        pid = next((p for p, lab in t["label"].items() if lab == normalize(label)), None)
        return sorted(t["wordings"].get(pid, ()))


def test_off_the_held_prefix_wins_as_before(table, monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    assert split_tail("date of birth of vincent fago", FRESH) == ("date", "birth of vincent fago")   # 0160's defect
    plan = QuestionPlan(relations=[None], tail="date of birth of Vincent Fago", n_hop=1)
    _plan2, rewrote = resolve_siblings(plan, Table(), FRESH, {}, question="What is the date of birth of Vincent Fago?")
    assert rewrote == [("date", "occurred on")]


def test_on_the_tables_whole_name_wins_over_a_shorter_held_prefix(table, monkeypatch):
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    for rel in ("date of birth", "date of death", "place of birth", "place of death"):
        assert split_tail(f"{rel} of vincent fago", FRESH) == (rel, "vincent fago")
    assert split_tail("date of battle of hastings", FRESH) == ("date", "battle of hastings")       # "date" alone: P585
    plan = QuestionPlan(relations=[None], tail="date of birth of Vincent Fago", n_hop=1)
    plan2, rewrote = resolve_siblings(plan, Table(), FRESH, {}, question="What is the date of birth of Vincent Fago?")
    assert rewrote == [] and plan2 == plan                    # "date of birth" is not held: no sibling, the loop fetches


def test_on_a_placed_relation_keeps_the_split_and_the_siblings_to_its_property(table, monkeypatch):
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    FA.pin({"case": "no_item", "pid": "P569", "run": "the date of birth"}, "Vincent Fago")
    assert FA.PIN.get()[:2] == ("vincent fago", "P569")
    assert split_tail("date of birth of Vincent Fago", None) == ("date of birth", "Vincent Fago")
    assert FA.split("date of birth of Jon Kolb", None) is None                 # another ask's tail: the pin is not its
    assert FA.sibling_ok("date of birth") and FA.sibling_ok("birth date") and not FA.sibling_ok("date")
    for case in ("stopped", "several", "form", "conflict"):
        FA.pin({"case": case, "pid": "P569"}, "Vincent Fago")
        assert FA.PIN.get() is None and FA.sibling_ok("date")


def test_off_no_pin_and_every_relation_may_be_translated(table, monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    FA.pin({"case": "no_item", "pid": "P569"}, "Vincent Fago")
    assert FA.PIN.get() is None and FA.sibling_ok("date") and FA.split("date of birth of x", "date") is None


def spans(question, labels=None):
    idx = NameIndex([])
    idx.labels = labels
    return [t for t, _, _ in idx.spans(question)]


@pytest.mark.parametrize("question,off,on", [
    ("What is Zuiho Yamaguchi's birthplace?", "Zuiho Yamaguchi's", "Zuiho Yamaguchi"),
    ("What was Lucien Chauvet's date of death?", "Lucien Chauvet's", "Lucien Chauvet"),
    ("What is Vincent Fago\u2019s birthday?", "Vincent Fago", "Vincent Fago"),   # the run stops at a curly one
    ("What was Charles Dickens' birthplace?", "Charles Dickens'", "Charles Dickens"),     # his own "s" is kept
    ("What is James's date of birth?", "James's", "James"),
    ("Where was Gus Grissom born?", "Gus Grissom", "Gus Grissom"),                          # no possessive
])
def test_the_possessive_leaves_the_run(question, off, on, monkeypatch):
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    assert spans(question) == [off]
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    assert spans(question) == [on]


def test_a_label_held_whole_keeps_its_s(monkeypatch):
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    assert spans("Who founded McDonald's?", labels=lambda t: t == "McDonald's") == ["McDonald's"]
    assert spans("Who founded McDonald's?") == ["McDonald"]          # no lookup handed in: the possessive's rule


def test_the_placement_places_the_name_without_its_possessive(monkeypatch):
    from cubbyllm.reasoning import place_subject
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    monkeypatch.delenv("CB_STATEMENT_TIME", raising=False)
    held = {"Vincent Fago", "Charles Dickens"}
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    assert [p[0] for p in place_subject.place("What is Vincent Fago's birthday?", [], held.__contains__)] == ["Vincent Fago"]
    assert [p[0] for p in place_subject.place("What was Charles Dickens' birthplace?", [], held.__contains__)] == [
        "Charles Dickens"]
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    assert [p[0] for p in place_subject.place("What is Vincent Fago's birthday?", [], held.__contains__)] != ["Vincent Fago"]


@pytest.mark.parametrize("question,index,off,on", [
    ("Quand est décédé Manu Bonmariage ?", ["Manu"], ["Manu"], ["Manu Bonmariage"]),
    ("On what date was Vytautas Kasiulis born?", ["Vytautas"], ["Vytautas"], ["Vytautas Kasiulis"]),
    ("What was Lucien Chauvet's date of death?", ["Lucien"], ["Lucien"], ["Lucien Chauvet"]),       # possessive too
    ("When was Will Smith born?", ["Will"], ["Will"], ["Will Smith"]),                    # a first name that is a word
    ("What is Rose Byrne's date of birth?", ["Rose"], ["Rose"], ["Rose Byrne"]),
    ("Where is the Gare de Lyon?", ["Gare de Lyon"], ["Gare de Lyon"], ["Gare de Lyon"]),   # the run is the index's
    ("Where was Victor Hugo born?", ["Victor Hugo"], ["Victor Hugo"], ["Victor Hugo"]),
    ("Where was Vytautas Kasiulis born?", ["kasiulis born"], ["Kasiulis born"], ["Kasiulis born"]),  # a crossing
    ("Is paris bigger than Lyon?", ["paris"], ["paris", "Lyon"], ["paris", "Lyon"]),      # no run meets it: kept
])
def test_a_run_holding_a_shorter_index_name_wins_over_it(question, index, off, on, monkeypatch):
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    idx = NameIndex(index)
    assert [t for t, _, _ in idx.spans(question)] == off
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    assert [t for t, _, _ in idx.spans(question)] == on


def test_the_stage_placement_is_untouched_by_the_run_rule(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    monkeypatch.delenv("CB_STATEMENT_TIME", raising=False)
    idx = NameIndex(["Manu"])
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    off = idx.spans("Quand est décédé Manu Bonmariage ?")
    monkeypatch.setenv("CB_FIRST_ASK", "1")
    assert idx.spans("Quand est décédé Manu Bonmariage ?") == off
