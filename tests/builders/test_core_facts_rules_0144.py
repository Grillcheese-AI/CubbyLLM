"""Order 0144, the facts builder's rules from Cowork's read of the frames sample (2026-12-24): a dead or dissolved
subject's undated value said in the past, never "as of"; a taxon name equal to the subject's own label is no fact in
that language; a monolingual text only in its own language; a birth or death place that is not a city, town or village
moved up its P131 chain (at most 3 steps), kept when none is found; P35 only on a sovereign state."""
from __future__ import annotations

import collections
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import core_facts_0144 as C  # noqa: E402
import core_facts_rules_0144 as R  # noqa: E402


class Fake:
    """A store: item -> {pid: [item values]}, with the labels and the Wikipedias C.Store gives."""

    def __init__(self, links, entities=None, labels=None):
        self.links, self.entities, self._labels = links, entities or {}, labels or {}
        self.props = {19: {"en": "place of birth", "fr": "lieu de naissance", "datatype": "wikibase:WikibaseItem"},
                      26: {"en": "spouse", "fr": "conjoint", "datatype": "wikibase:WikibaseItem"},
                      35: {"en": "head of state", "fr": "chef d'État", "datatype": "wikibase:WikibaseItem"},
                      225: {"en": "taxon name", "fr": "nom scientifique", "datatype": "wikibase:String"},
                      1843: {"en": "taxon common name", "fr": "nom vernaculaire",
                             "datatype": "wikibase:Monolingualtext"}}

    def items(self, q, pid):
        return list(self.links.get(q, {}).get(pid, []))

    def get(self, q):
        return self.entities.get(q, {"found": True, "statements": [], "nodes": {}})

    def labels(self, ids, lang):
        return {i: self._labels.get((i, lang)) for i in ids}

    def n(self, q):
        return 100


LINKS = {"Qhosp": {31: ["Q16917"], 131: ["Qborough"]}, "Q16917": {279: ["Qbuilding"]},
         "Qborough": {31: ["Qdistrict"], 131: ["Qcity"]}, "Qcity": {31: ["Q1549591"]}, "Q1549591": {279: ["Q515"]},
         "Qnowhere": {31: ["Qbuilding"]},
         "Qfrance": {31: ["Q3624078"]}, "Qandorra_la_vella": {31: ["Q515"]}}


def test_a_place_that_is_not_a_settlement_moves_up_its_admin_chain():
    st = Fake(LINKS)
    assert R.settle(st, "Qcity") == "Qcity"                       # a city stays (through big city -> city)
    assert R.settle(st, "Qhosp") == "Qcity"                       # hospital -> borough -> city: 2 steps
    assert R.settle(st, "Qnowhere") is None                        # none found: the builder keeps the value


def test_head_of_state_only_on_a_sovereign_state():
    st = Fake(LINKS)
    assert R.sovereign(st, "Qfrance") and not R.sovereign(st, "Qandorra_la_vella")


def test_a_monolingual_text_only_in_its_own_language():
    assert R.say_both(None, {"mono": ("Amphibians", "en")}, None, "wikibase:Monolingualtext", {}, {}) == \
        ("Amphibians", None)
    assert R.say_both(None, {"mono": ("amphibiens", "fr")}, None, "wikibase:Monolingualtext", {}, {}) == \
        (None, "amphibiens")


def test_a_taxon_name_that_is_the_subjects_own_label_is_no_fact():
    assert R.not_own_label(225, "Citrullus lanatus", "Citrullus lanatus") is None
    assert R.not_own_label(225, "Citrullus lanatus", "pastèque") == "Citrullus lanatus"
    assert R.not_own_label(26, "Yaśodharā", "Yaśodharā") == "Yaśodharā"   # only the taxon name


def test_the_subjects_own_labels_come_from_its_names_before_the_stores_lookup():
    class St:
        def labels(self, qs, lang):
            return {q: f"looked-up {lang}" for q in qs}
    e = {"names": [["en", 0, "Watermelon"], ["fr", 1, "melon d'eau"], ["mul", 0, "Citrullus lanatus"]]}
    assert R.own_labels(e, St(), "Q1") == ("Watermelon", "Citrullus lanatus")   # fr's alias is no label: mul
    assert R.own_labels({"names": [["de", 0, "Wassermelone"]]}, St(), "Q1") == ("looked-up en", "looked-up fr")
    assert R.own_labels({}, St(), "Q1") == ("looked-up en", "looked-up fr")


def _stmt(pid, value, **kw):
    return {"pid": pid, "best": True, "value": value, "hot_qualifiers": [], **kw}


def test_the_builder_applies_the_rules(monkeypatch):
    from cubbyllm.worlds import wd_store_values as vals
    monkeypatch.setattr(vals, "kept", lambda s, ts: True)
    ents = {"Qbuddha": {"found": True, "nodes": {}, "statements": [
                _stmt(570, {"typed": ["-0480"]}), _stmt(26, {"entity": "Qwife"})]},
            "Qmelon": {"found": True, "nodes": {}, "statements": [
                _stmt(225, {"str": "Citrullus lanatus"}), _stmt(1843, {"mono": ("watermelon", "en")}),
                _stmt(1843, {"mono": ("Wassermelone", "de")}), _stmt(1843, {"mono": ("pastèque", "fr")})]},
            "Qmozart": {"found": True, "nodes": {}, "statements": [_stmt(19, {"entity": "Qhosp"})]},
            "Qandorra_la_vella": {"found": True, "nodes": {}, "statements": [_stmt(35, {"entity": "Qking"})]}}
    labels = {("Qwife", "en"): "Yaśodharā", ("Qwife", "fr"): "Yasodhara", ("Qcity", "en"): "Salzburg",
              ("Qcity", "fr"): "Salzbourg", ("Qmelon", "en"): "watermelon", ("Qmelon", "fr"): "Citrullus lanatus",
              ("Qking", "en"): "a king", ("Qking", "fr"): "un roi"}
    st = Fake(LINKS, ents, labels)
    monkeypatch.setitem(C.PROPS, "person", [19, 26])
    monkeypatch.setitem(C.PROPS, "taxon", [225, 1843])
    monkeypatch.setitem(C.PROPS, "place", [35])
    import cubbyllm.worlds.hdc_world as hw
    monkeypatch.setattr(hw, "TIME_SENSITIVE", {"P26"})
    why = collections.Counter()
    [wife] = C.facts(st, "Qbuddha", "person", why)
    assert wife["when"] == {"how": "past"}                         # never "as of 2025" on the dead
    melon = C.facts(st, "Qmelon", "taxon", why)
    name = [f for f in melon if f["pid"] == 225]
    assert name[0]["value_en"] == "Citrullus lanatus" and name[0]["value_fr"] is None
    common = sorted(((f["value_en"] or ""), (f["value_fr"] or "")) for f in melon if f["pid"] == 1843)
    assert common == [("", "pastèque"), ("watermelon", "")]    # each in its own language; German left out
    [born] = C.facts(st, "Qmozart", "person", why)
    assert born["value_id"] == "Qcity" and born["value_en"] == "Salzburg" and born["moved"]
    assert C.facts(st, "Qandorra_la_vella", "place", why) == [] and why["p35_not_a_state_dropped"] == 1
    assert why["place_moved_up_p131"] == 1


def test_a_dropped_entity_is_skipped_and_the_next_takes_its_place(tmp_path, monkeypatch):
    """The fictional ones leave the facts shard (Cowork, 2026-12-26 01:49): ``--drop`` skips them, counted."""
    import json
    import numpy as np
    import cubbyllm.local_paths as lp
    import cubby_serve.board.store_client as sc

    class St:
        _e: dict = {}

        def get(self, q):
            return {"found": True}

        def items(self, q, pid):
            return []
    monkeypatch.setattr(lp, "value", lambda k: str(tmp_path / k))
    monkeypatch.setattr(sc, "StoreClient", lambda exe, store: type("S", (), {"ask": None})())
    monkeypatch.setattr(C, "Store", lambda ask, wp: St())
    monkeypatch.setattr(C, "kind_of", lambda st, q, roots: "other")
    monkeypatch.setattr(C, "facts", lambda st, q, k, why: [{"q": q, "kind": k}])
    monkeypatch.setattr(C, "ROOT", tmp_path)
    (tmp_path / "validation" / "logs").mkdir(parents=True)
    np.save(tmp_path / "wp.npy", np.full(5, 40))
    (tmp_path / "wp.json").write_text("{}", encoding="utf-8")
    (tmp_path / "walk.txt").write_text("Q1\nQ2\nQ3\nQ4\n", encoding="utf-8")
    (tmp_path / "drop.txt").write_text("Q2\n", encoding="utf-8")
    out = tmp_path / "facts.jsonl"
    assert C.main(["--entities", str(tmp_path / "walk.txt"), "--drop", str(tmp_path / "drop.txt"), "--pilot", "2",
                   "--counts", str(tmp_path / "wp.npy"), "--out", str(out)]) == 0
    assert [json.loads(t)["q"] for t in out.read_text(encoding="utf-8").split("\n") if t] == ["Q1", "Q3"]
    rep = json.loads(next((tmp_path / "validation" / "logs").glob("core_facts_0144_dev_*.json")).read_text("utf-8"))
    assert rep["rules"]["skipped_fictional"] == 1 and rep["top_items_absent_from_store"] == 0
