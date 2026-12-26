"""Order 0144's development facts, what fills their gaps (``validation/builders/dev_facts_fill_0144.py``; Cowork,
2026-12-25 23:49): the held-out tail holds only tail entities' facts and covers what the trainer holds out, whether
sized with or without the world lines; the default article only for a class measured at 99% or more, counted, never
on a value; the counted tables merge.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "validation", "builders"))

import dev_facts_0144 as D  # noqa: E402
import dev_facts_write_0144 as W  # noqa: E402
from test_dev_facts_0144 import N_ENT, TAIL, _args, _lines, built  # noqa: E402,F401  (the fixture too)


def test_the_held_out_tail_holds_only_tail_facts_and_covers_what_the_trainer_holds_out(tmp_path, built):
    assert {q for q, _lang in built["tail"]} == {f"Q{1000 + i}" for i in range(N_ENT, N_ENT + TAIL)}
    tier = set(_lines(built)) | built["never_train_sentences"] | {q["sentence"] for q in built["questions"]}
    assert not tier & {s for fs in built["tail"].values() for _k, _e, ss in fs for s in ss}
    assert W.run(_args(tmp_path, built)) == 0
    n = len(np.fromfile(tmp_path / "w" / "dev_facts.u32", dtype=np.uint32))
    meta = json.loads((tmp_path / "w" / "dev_facts_meta.json").read_text(encoding="utf-8"))
    end = int(np.load(tmp_path / "w" / "dev_facts_lines.npz")["end"].max())   # the last tier line's end
    for n_line in (0, 15):                           # held out on the shard as written, or with its world lines
        staged = n + n_line * meta["shard"]["documents"]
        hold = min(2_000_000, int(0.05 * staged))
        assert end + n_line * meta["documents"] <= staged - hold      # no tier line in the held-out tail
    assert meta["held_out_tail"]["tokens"] == n - meta["tokens"]


def test_the_default_article_only_where_its_class_measured_99_percent():
    import dev_facts_fill_0144 as G
    import frames_articles_0144 as A

    def person(i, covered=True):
        return {"q": f"Q{3000 + i}", "kind": "person", "pid": 19, "subject_en": f"Pers{i}", "subject_fr": f"Pers{i}",
                "value_en": f"Town{i}", "value_fr": f"Town{i}", "value_id": f"Q{6000 + i}", "when": None,
                "ended": False}
    rows = [person(i) for i in range(40)]
    table = {lang: {**{f"Pers{i}": {"article": "none"} for i in range(35)},
                    **{f"Town{i}": {"article": "none", "gender": "f"} for i in range(40)}} for lang in ("en", "fr")}
    b = D.build(rows, table, None, 40, 40)
    rep = b["default_article"]
    assert rep["person/en"]["applied"] and rep["person/en"]["covered"] == 35 and rep["person/en"]["no_article"] == 1.0
    for lang in ("en", "fr"):                     # the 5 uncovered persons, in the languages their arms say
        want = sum(lang in b["plan"][f"Q{3000 + i}"][1] for i in range(35, 40))
        assert rep[f"person/{lang}"]["facts_added"] == want > 0 and rep[f"person/{lang}"]["expected_slips"] == 0.0
    assert {q for q, _lang in b["per"]} == {f"Q{3000 + i}" for i in range(40)}       # the 5 uncovered said too
    slip = {lang: dict(t, Pers0={"article": "the"}) for lang, t in table.items()}   # 34 of 35: 97%, under 99%
    b2 = D.build(rows, slip, None, 40, 40)
    assert not b2["default_article"]["person/en"]["applied"]
    assert {q for q, _lang in b2["per"]} == {f"Q{3000 + i}" for i in range(35)}     # the rule: no entry, no sentence
    novalue = {lang: {k: v for k, v in t.items() if k != "Town0"} for lang, t in table.items()}
    assert "Q3000" not in {q for q, _lang in D.build(rows, novalue, None, 40, 40)["per"]}   # never on a value
    assert A.subject_class("taxon", "Panthera leo") == "latin" and A.subject_class("taxon", "Lion") is None
    assert G.enough(101, 2000, 10, 3) and not G.enough(100, 2000, 10, 3)           # 5% of 2,030 is 101
    assert G.enough(50, 10 ** 9, 0, 0, val=50) and not G.enough(49, 10 ** 9, 0, 0, val=50)   # capped at val


def test_the_tables_merge_each_languages_labels(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"en": {"X": {"article": "the"}}, "fr": {}}), encoding="utf-8")
    b.write_text(json.dumps({"en": {"X": {"article": "none"}, "Y": {"article": None}}, "fr": {"Z": {}}}),
                 encoding="utf-8")
    assert W.merged([str(a), str(b)]) == {"en": {"X": {"article": "the"}, "Y": {"article": None}}, "fr": {"Z": {}}}
    assert W.merged(None) is None and W.merged([]) is None


def test_held_sets_sharing_a_basename_are_each_checked(tmp_path, built):
    import dev_facts_checks_0144 as C
    assert C.names(["root/d/rel/acc/set.jsonl", "root/d/sub/acc/set.jsonl", "root/d/x/z.json"]) == {
        "root/d/rel/acc/set.jsonl": "rel/acc/set.jsonl", "root/d/sub/acc/set.jsonl": "sub/acc/set.jsonl",
        "root/d/x/z.json": "z.json"}
    line = max(_lines(built), key=len)
    for d, text in (("one", line), ("two", "nothing in this one shares a run of words")):
        (tmp_path / d).mkdir()
        (tmp_path / d / "set.jsonl").write_text(json.dumps({"q": text}) + "\n", encoding="utf-8")
    held = [str(tmp_path / d / "set.jsonl") for d in ("one", "two")]
    assert W.run(_args(tmp_path, built, held)) == 0
    meta = json.loads((tmp_path / "w" / "dev_facts_meta.json").read_text(encoding="utf-8"))
    assert meta["held_sets_checked"] == ["one/set.jsonl", "two/set.jsonl"]
    assert meta["left_out"]["left_out_held_set_text"] >= 1          # the first file's line: not overwritten


def test_a_dropped_entity_is_never_drawn_and_the_next_takes_its_place():
    from test_dev_facts_0144 import N_SHOWN, _rows
    rows = _rows()
    b = D.build(rows, None, None, N_ENT, N_SHOWN, drop=frozenset({"Q1000", "Q1003"}))
    assert b["counts"]["left_out_dropped_entities"] == 2
    assert "Q1000" not in b["plan"] and "Q1003" not in b["plan"] and len(b["plan"]) == N_ENT
    assert f"Q{1000 + N_ENT}" in b["plan"] and f"Q{1000 + N_ENT + 1}" in b["plan"]   # the tail's first two moved up
    assert not {"Q1000", "Q1003"} & {q for q, _lang in b["tail"]}
