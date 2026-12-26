"""Order 0144's development facts (``validation/builders/dev_facts_0144.py``): what step 2 and its acceptance pin.

- the draw: the top of the ranking, 0109's held entities out, in the seeded hash's order;
- the tiers and languages: exact thirds and the half / quarter / quarter split, a French-only entity with a fact
  lacking French moved to English;
- each fact's exposures, counted in the written text, its training frames cycling;
- no held-out frame and no never-shown fact in the text; the canary at 0; no line sharing a held set's n-gram;
- the checks fail when each is broken; the shard's ids decode to the documents; the questions' prompts lead to
  their values.
Synthetic facts and a character tokenizer: no store, no table, no private file.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "validation", "builders"))

import dev_facts_0144 as D  # noqa: E402
import dev_facts_checks_0144 as C  # noqa: E402
import dev_facts_write_0144 as W  # noqa: E402
import frames_0144 as F  # noqa: E402

PIDS = (17, 36, 19, 31)
N_ENT, N_SHOWN, TAIL = 30, 24, 6


def _rows(no_fr=(5, 11), n=N_ENT + TAIL):
    """``n`` entities, 2 to 4 facts each; the entities in ``no_fr`` hold a fact with no French label. Those past
    N_ENT are the held-out tail's."""
    rows = []
    for i in range(n):
        for k, pid in enumerate(PIDS[:2 + i % 3]):
            fr = None if (i in no_fr and k == 0) else f"Valeur{i}x{k}"
            rows.append({"q": f"Q{1000 + i}", "kind": "place", "pid": pid, "subject_en": f"Ent{i}",
                         "subject_fr": f"Ent{i}", "value_en": f"Value{i}x{k}", "value_fr": fr,
                         "value_id": f"Q{5000 + 10 * i + k}", "when": None, "ended": False})
    return rows


@pytest.fixture(scope="module")
def built():
    return D.build(_rows(), None, None, N_ENT, N_SHOWN)


def _lines(b) -> collections.Counter:
    c = collections.Counter()
    for u in b["units"]:
        c.update(D.document(b["per"], *u).split("\n"))
    return c


def test_the_draw_is_the_top_less_0109s_held_in_hash_order():
    wp = np.arange(5000)[::-1].copy()                       # item i has 5000 - i Wikipedias: Q0 first
    got = D.draw(wp, top=1000, seed=144)
    top = {f"Q{i}" for i in range(1000)}
    assert set(got) == {q for q in top if not D.held_0109(q)} and len(got) < 1000
    assert got == sorted(got, key=lambda q: D.dev_key(q, 144)) and got == D.draw(wp, top=1000, seed=144)
    assert got != D.draw(wp, top=1000, seed=145)


def test_tiers_and_languages(built):
    plan = built["plan"]
    tiers = collections.Counter(t for t, _l in plan.values())
    assert tiers == {30: 8, 60: 8, 100: 8, None: N_ENT - N_SHOWN}
    arms = collections.Counter(langs for t, langs in plan.values() if t is not None)
    assert arms[("en", "fr")] == 12 and arms[("en",)] + arms[("fr",)] == 12
    assert plan["Q1011"] == (100, ("en",))                   # position 11: arm "fr", a fact with no French label
    assert plan["Q1005"][1] == ("en", "fr")                  # position 5: both; its fact without French goes English


def test_exposures_as_counted_in_the_text(built):
    lines = _lines(built)
    assert lines == C.expected_lines(built["per"])
    for (key, lang), e in built["expo"].items():
        q, k = key.split(":")
        tier, langs = built["plan"][q]
        f = built["by"][q][int(k)]
        shown_in = [x for x in langs if x == "en" or f.get("value_fr")]
        assert e == tier // len(shown_in) and lang in shown_in
        ss = [s[0] for s in (D.said(f, t, lang, None) for t in F.train(f["pid"], lang)) if s]
        assert sum(lines[s] for s in ss) == e and all(lines[s] > 0 for s in ss)   # every training frame is used


def test_nothing_held_or_never_shown_in_the_text(built):
    lines = _lines(built)
    assert not any(q["sentence"] in lines for q in built["questions"])
    assert built["never_train_sentences"] and not (built["never_train_sentences"] & set(lines))
    never = {q for q, (t, _l) in built["plan"].items() if t is None}
    assert not any(f"Ent{int(q[1:]) - 1000}" in s.split() for q in never for s in lines)
    assert C.check(lines, built, {}, None) == {}


def test_the_questions(built):
    qs = built["questions"]
    assert {q["lang"] for q in qs} == {"en", "fr"} and {q["frame"] for q in qs} == {0, 1}
    for q in qs:
        assert q["sentence"].startswith(q["prompt"] + q["value"]) and q["prompt"][-1:] in (" ", ":", "'")
    never = [q for q in qs if not q["shown"]]
    assert {q["q"] for q in never} == {f"Q{1000 + i}" for i in range(N_SHOWN, N_ENT)}
    cross = [q for q in qs if q["shown"] and q["lang"] not in q["shown"]]
    assert cross and all(len(q["shown"]) == 1 for q in cross)
    assert not [q for q in qs if q["lang"] == "fr" and q["q"] == "Q1005" and q["fact"].endswith(":0")]


def test_a_namesakes_fact_is_not_read_as_never_shown():
    rows = _rows(n=N_ENT)
    twin = [dict(r, q="Q2029") for r in rows if r["q"] == "Q1000"]    # the last (never-shown) entity: Ent0's twin
    rows = [r for r in rows if r["q"] != "Q1029"] + twin
    b = D.build(rows, None, None, N_ENT, N_SHOWN)
    assert b["plan"]["Q2029"] == (None, ())
    assert b["counts"]["never_shown_said_by_a_namesake"] == len(twin)
    assert not [q for q in b["questions"] if q["q"] == "Q2029"]
    assert C.check(_lines(b), b, {}, None) == {}


def test_an_unfilled_slot_is_never_said():
    f = {"q": "Q1", "kind": "place", "pid": 17, "subject_en": "A", "subject_fr": "A", "value_en": "B",
         "value_fr": "B", "value_id": "Q2", "when": None, "ended": False}
    assert D.said(f, "{s} est {un} pays : {o}.", "fr", None) is None
    assert D.said(f, "{s} is in {o}.", "en", None) == ("A is in B.", "A is in ", "B")


def _unique_six(lines) -> str:
    for line in sorted(lines, key=len, reverse=True):
        w = C.WORD.findall(line)
        for i in range(1, len(w) - 6):
            g = tuple(x.lower() for x in w[i:i + 6])
            if sum(g in C.grams_of(o, line=True) for o in lines) == 1:
                return " ".join(g)
    raise AssertionError("no 6-word run held by one line alone")


def test_the_checks_fail_when_broken(built):
    lines = _lines(built)
    bad = collections.Counter(lines)
    bad[built["questions"][0]["sentence"]] += 1
    bad[next(iter(built["never_train_sentences"]))] += 1
    bad[f"see {C.CANARY}"] += 1
    fail = C.check(bad, built, {}, None)
    assert set(fail) == {"held_frame_in_training", "never_shown_in_training", "exposures", "canary"}
    one = collections.Counter(lines)
    one[next(iter(lines))] += 1
    assert set(C.check(one, built, {}, None)) == {"exposures"}
    six = _unique_six(lines)                               # 6 of one line's words, inside it, in no other line
    assert C.check(lines, built, {"a.jsonl": C.grams_of(six)}, None) == {"held_set_text": {"a.jsonl": 1}}
    assert C.check(lines, built, {"b.jsonl": C.grams_of("nothing here is in any line at all")}, None) == {}


def test_grams_and_held_texts(tmp_path):
    assert C.grams_of("one two three four") == set()
    assert C.grams_of("a b c d e f") == {("a", "b", "c", "d", "e", "f")}
    assert len(C.grams_of(" ".join("abcdefghij"))) == 3
    p = tmp_path / "h.jsonl"
    p.write_text(json.dumps({"q": "who wrote the book of the year", "a": ["x"]}) + "\n", encoding="utf-8")
    assert C.held_grams([str(p)])[str(p)] == {tuple("who wrote the book of the year".split())}


def _char_tokenizer(path, chars):
    tokenizers = pytest.importorskip("tokenizers")
    vocab = {c: i for i, c in enumerate(sorted(chars))}
    vocab["<unk>"] = len(vocab)
    tk = tokenizers.Tokenizer(tokenizers.models.WordLevel(vocab, unk_token="<unk>"))
    tk.pre_tokenizer = tokenizers.pre_tokenizers.Split(tokenizers.Regex(r"[\s\S]"), behavior="isolated")
    tk.add_special_tokens(["</s>"])
    tk.save(str(path))
    return {i: c for c, i in vocab.items()}, tk.token_to_id("</s>")


def _chars(built) -> set:
    tail = [s for fs in built["tail"].values() for _k, _e, ss in fs for s in ss]
    return set("".join(D.document(built["per"], *u) for u in built["units"])) | set("".join(tail)) | set(
        "world: reality\n")


def test_the_written_shard_and_questions(tmp_path, built):
    docs = [D.document(built["per"], *u) for u in built["units"]]
    inv, eos = _char_tokenizer(tmp_path / "tk.json", _chars(built))
    (tmp_path / "facts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in _rows()), encoding="utf-8")
    a = argparse.Namespace(facts=str(tmp_path / "facts.jsonl"), tokenizer=str(tmp_path / "tk.json"),
                           work=str(tmp_path / "w"), articles=None, eval=[], n_ent=N_ENT, n_shown=N_SHOWN)
    assert W.run(a) == 0
    ids = np.fromfile(tmp_path / "w" / "dev_facts.u32", dtype=np.uint32)
    got = "".join("\x00" if i == eos else inv[int(i)] for i in ids).split("\x00")
    assert got[-1] == "" and got[:len(docs)] == docs
    tail = {(q, lang): {s for _k, _e, ss in fs for s in ss} for (q, lang), fs in built["tail"].items()}
    assert all(any(set(d.split("\n")) <= v for v in tail.values()) for d in got[len(docs):-1])
    meta = json.loads((tmp_path / "w" / "dev_facts_meta.json").read_text(encoding="utf-8"))
    assert meta["checks"] == "passed" and meta["documents"] == len(docs) and meta["shard"]["tokens"] == len(ids)
    assert meta["shard"]["documents"] == len(got) - 1 and meta["held_out_tail"]["documents"] == len(got) - 1 - len(docs)
    assert meta["entities"] == N_ENT and not (tmp_path / "w" / "dev_facts.u32.tmp").exists()
    qs = [json.loads(t) for t in open(tmp_path / "w" / "dev_facts_questions.local.jsonl", encoding="utf-8")]
    assert qs == built["questions"]
    sp = np.load(tmp_path / "w" / "dev_facts_lines.npz")
    keys = json.loads((tmp_path / "w" / "dev_facts_facts.json").read_text(encoding="utf-8"))
    text = "".join("\x00" if i == eos else inv[int(i)] for i in ids)    # a character a token: spans are characters
    pairs = [p for u in built["units"] for p in D.lines_keys(built["per"], *u)]
    assert len(sp["start"]) == len(pairs) == sum(_lines(built).values())
    for j in range(0, len(pairs), 97):
        got = text[sp["start"][j]:sp["end"][j]]
        assert got.lstrip("\n") == pairs[j][0] and keys[sp["fact"][j]] == pairs[j][1]
    starts, ends = sp["start"].astype(np.int64), sp["end"].astype(np.int64)
    assert (starts[1:] >= ends[:-1]).all() and (ends > starts).all()       # in order, never overlapping
    assert np.bincount(sp["fact"]).sum() == len(pairs) and set(np.unique(sp["lang"])) <= {0, 1}
    assert W.labels(_rows(), 2) == {"en": sorted({"Ent0", "Ent1", "Value0x0", "Value0x1", "Value1x0", "Value1x1",
                                                  "Value1x2"}),
                                    "fr": sorted({"Ent0", "Ent1", "Valeur0x0", "Valeur0x1", "Valeur1x0",
                                                  "Valeur1x1", "Valeur1x2"})}


def test_a_fact_sharing_a_held_sets_text_is_left_out(built):
    line = max(_lines(built), key=len)
    g = C.grams_of(" ".join(C.WORD.findall(line)[1:7]))
    b = D.build(_rows(), None, None, N_ENT, N_SHOWN, banned=lambda s: bool(C.grams_of(s, line=True) & g))
    lines = _lines(b)
    assert b["counts"]["left_out_held_set_text"] >= 1 and line not in lines
    assert C.check(lines, b, {"held": g}, None) == {}
    gone = {q["fact"] for q in built["questions"]} - {q["fact"] for q in b["questions"]}
    assert gone and all(not any(k == f for k in b["expo"]) for f in gone)


def _args(tmp_path, built, eval_=()):
    _char_tokenizer(tmp_path / "tk.json", _chars(built))
    (tmp_path / "facts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in _rows()), encoding="utf-8")
    return argparse.Namespace(facts=str(tmp_path / "facts.jsonl"), tokenizer=str(tmp_path / "tk.json"),
                              work=str(tmp_path / "w"), articles=None, eval=list(eval_), n_ent=N_ENT,
                              n_shown=N_SHOWN)


def test_a_held_text_leaves_its_fact_out_of_the_run(tmp_path, built):
    line = max(_lines(built), key=len)
    (tmp_path / "held.txt").write_text(line + "\n", encoding="utf-8")
    assert W.run(_args(tmp_path, built, [str(tmp_path / "held.txt")])) == 0
    meta = json.loads((tmp_path / "w" / "dev_facts_meta.json").read_text(encoding="utf-8"))
    assert meta["checks"] == "passed" and meta["left_out"]["left_out_held_set_text"] >= 1
    assert meta["held_sets_checked"] == ["held.txt"]


def test_a_failed_check_leaves_no_shard(tmp_path, built, monkeypatch):
    monkeypatch.setattr(C, "check", lambda *a, **k: {"canary": 1})
    assert W.run(_args(tmp_path, built)) == 1
    assert not (tmp_path / "w" / "dev_facts.u32").exists()
    assert not (tmp_path / "w" / "dev_facts_questions.local.jsonl").exists()
    meta = json.loads((tmp_path / "w" / "dev_facts_meta.json").read_text(encoding="utf-8"))
    assert meta["checks"] == {"canary": 1}
