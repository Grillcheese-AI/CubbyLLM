"""Order 0159: the fresh set's builder, pinned on planted cases (no store, no model): the unseen wordings' file (the
shape of Cowork's 09:27 note) is checked entry by entry and picked by the item's sex; a row's label names one item, a
spent pair is never asked, an item is asked once, a wording with two forms draws only items whose sex the store
states; the present class's pool is the store's reverse lookup on P186; the classes are ruling 5's."""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import fr_birth_set_0159 as F  # noqa: E402

MALE, FEMALE = "Q6581097", "Q6581072"


def best(v):
    return {"best": True, "value": {"entity": v}}


class FakeStore:
    """Q1 "Jean Dupont" (male), Q2 "Marie Curie" (female), Q3 "Alex Roy" (no sex stated), Q4 "Paul Simon" shares his
    label with Q9; each born in Q10 and dead in Q11. Q20 "tour Eiffel" is made of iron (Q677) and Q21 "Le Penseur" of
    bronze (Q34095); Q22 points at iron by another relation."""
    LABELS = {"Q1": "Jean Dupont", "Q2": "Marie Curie", "Q3": "Alex Roy", "Q4": "Paul Simon", "Q9": "Paul Simon",
              "Q20": "tour Eiffel", "Q21": "Le Penseur", "Q22": "Mine de fer"}

    def __init__(self):
        sexes = {"Q1": [best(MALE)], "Q2": [best(FEMALE)]}
        self.st = {q: {19: [best("Q10")], 20: [best("Q11")], 21: sexes.get(q, [])} for q in list(self.LABELS)[:5]}
        self.st["Q20"] = {186: [best("Q677")]}
        self.st["Q21"] = {186: [best("Q34095")]}

    def truthy(self, qid, pid):
        return self.st.get(qid, {}).get(pid, [])

    def names(self, qid):
        return [f"Name {qid}"]

    def items(self, text):
        return {q for q, lab in self.LABELS.items() if lab == text}

    def label(self, qid, lang):
        return self.LABELS.get(qid)

    def ask(self, req):
        assert req["op"] == "pointing_at"
        hits = {"Q677": [[186, "Q20", 1, True], [1056, "Q22", 1, True]], "Q34095": [[186, "Q21", 1, True]]}
        return {"hits": hits.get(req["value"], [])}


POOL = [(q, lab) for q, lab in FakeStore.LABELS.items() if q in ("Q1", "Q2", "Q3", "Q4")]
ENTRY = {"lang": "fr", "relation": "place of birth", "rows": 2, "m": "Dans quelle ville {S} est-il né ?",
         "f": "Dans quelle ville {S} est-elle née ?"}


def wordings(tmp_path, entries):
    p = tmp_path / "unseen.json"
    p.write_text(entries if isinstance(entries, str) else json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    return str(p)


def test_the_unseen_file_is_read_as_cowork_wrote_its_shape(tmp_path):
    same = {"lang": "en", "relation": "date of death", "rows": 10, "m": "In which year did {S} die?",
            "f": "In which year did {S} die?"}
    got = F.read_unseen(wordings(tmp_path, [ENTRY, same]))
    assert [(e["lang"], e["relation"], e["rows"]) for e in got] == [("fr", "place of birth", 2), ("en", "date of death", 10)]


@pytest.mark.parametrize("bad, why", [
    ({**ENTRY, "m": "Où est né ?"}, "{S} not once in m and f"),
    ({**ENTRY, "f": "{S} et {S} ?"}, "{S} not once in m and f"),
    ({**ENTRY, "f": "Où {S} est-{elle} ?"}, "{S} not once in m and f"),
    ({k: v for k, v in ENTRY.items() if k != "f"}, "not an object with m and f"),
    ({**ENTRY, "relation": "residence"}, "relation not one of"),
    ({**ENTRY, "lang": "de"}, "lang not fr or en"),
    ({**ENTRY, "rows": 0}, "rows not a positive number"),
    ({**ENTRY, "rows": True}, "rows not a positive number"),
    ("a string", "not an object with m and f"),
])
def test_an_entry_that_breaks_a_rule_stops_the_build_with_its_number(tmp_path, bad, why):
    with pytest.raises(SystemExit, match=f"entry 2: {why}"):
        F.read_unseen(wordings(tmp_path, [ENTRY, bad]))


@pytest.mark.parametrize("text, why", [("not json", "not JSON"), ('{"lang": "fr"}', "not a JSON list")])
def test_a_file_not_a_json_list_stops_the_build(tmp_path, text, why):
    with pytest.raises(SystemExit, match=why):
        F.read_unseen(wordings(tmp_path, text))


def test_a_row_names_one_item_unspent_once_and_two_forms_only_where_the_sex_is_stated():
    st, used = FakeStore(), set()
    got = F.draw(st, POOL, "seen_ne", 30, 19, "fr", F.CLASSES["seen_ne"][3], "s", {("Q2", "P20")}, used)
    assert sorted(r["qid"] for r in got) == ["Q1", "Q2"]           # Q3 states no sex; Paul Simon names two items
    assert {r["qid"]: r["text"] for r in got} == {"Q1": "Où est né Jean Dupont ?", "Q2": "Où est née Marie Curie ?"}
    assert all(r["truth"] == {"id": "Q10", "names": ["Name Q10"]} and r["held"] == [r["truth"]] for r in got)
    more = F.draw(st, POOL, "seen_noun", 30, 19, "fr", F.CLASSES["seen_noun"][3], "s", set(), used)
    assert [r["qid"] for r in more] == ["Q3"]                        # once each; a one-form wording takes Q3
    dead = F.draw(st, POOL, "seen_mort", 30, 20, "fr", F.CLASSES["seen_mort"][3], "s", {("Q2", "P20")}, set())
    assert sorted(r["qid"] for r in dead) == ["Q1"]                  # Q2's death is a spent pair


def test_the_same_salt_draws_the_same_rows():
    st = FakeStore()
    asks = F.CLASSES["seen_noun"][3]
    a = [r["qid"] for r in F.draw(st, POOL, "seen_noun", 3, 19, "fr", asks, "one", set(), set())]
    b = [r["qid"] for r in F.draw(st, POOL, "seen_noun", 3, 19, "fr", asks, "one", set(), set())]
    assert a == b and len(a) == 3


def test_the_unseen_class_picks_by_sex_and_keeps_its_wording(tmp_path):
    plain = {"lang": "fr", "relation": "place of death", "rows": 1, "m": "Quel est le lieu de décès de {S} ?",
             "f": "Quel est le lieu de décès de {S} ?"}
    got = F.unseen(FakeStore(), {"fr": POOL, "en": []}, F.read_unseen(wordings(tmp_path, [ENTRY, plain])), "s", set(),
                   set())
    assert [(r["cls"], r["relation"], r["wording"]) for r in got] == \
        [("unseen", "place of birth", ENTRY["m"])] * 2 + [("unseen", "place of death", plain["m"])]
    assert {r["text"] for r in got[:2]} == {"Dans quelle ville Jean Dupont est-il né ?",
                                            "Dans quelle ville Marie Curie est-elle née ?"}
    assert got[2]["qid"] == "Q3" and got[2]["pid"] == "P20"          # one form: no sex asked; the two used are out
    assert len({r["id"] for r in got}) == 3


def test_the_present_pool_is_the_reverse_lookup_on_p186_only():
    st = FakeStore()
    pool = F.made_pool(st)
    assert pool == [("Q20", None), ("Q21", None)]                    # Q22 points at iron by another relation
    got = F.draw(st, pool, "present", 20, 186, "fr", F.CLASSES["present"][3], "s", set(), set())
    assert [r["text"] for r in got] == ["De quoi est fait Le Penseur ?"]   # "tour Eiffel": no capital (ruling 9)
    assert {r["qid"]: r["truth"]["id"] for r in got} == {"Q21": "Q34095"}


def test_ruling_9s_label_a_capital_and_at_most_four_words():
    assert F.present_label("Le Penseur") and F.present_label("La Joconde de Vinci")
    assert not F.present_label("tour Eiffel") and not F.present_label("")
    assert not F.present_label("Saint Sébastien et saint Roch")                     # five words
    assert F.present_label("Tour Eiffel")


def test_the_look_draws_the_class_with_its_own_salt_and_ids():
    import look_0159 as K
    st = FakeStore()
    st.LABELS = {**st.LABELS, "Q20": "Tour Eiffel"}
    rows = K.look(st, "look-salt", set())
    assert sorted(r["id"] for r in rows) == ["look_present_000", "look_present_001"]
    assert {r["cls"] for r in rows} == {"present"} and {r["pid"] for r in rows} == {"P186"}
    assert K.look(st, "look-salt", {("Q20", "P186")})[0]["qid"] == "Q21"            # a spent pair stays out


def test_ruling_5s_classes():
    sizes = {c: n for c, (n, *_r) in F.CLASSES.items()}
    assert sizes == {"seen_ne": 30, "seen_mort": 30, "seen_inv": 30, "seen_noun": 30, "ctl_en": 20, "ctl_fr": 20,
                     "present": 20, "date_ne": 20, "date_inv": 20, "date_noun": 20}
    assert sum(sizes.values()) + 80 == 320                           # with Cowork's 80 unseen
