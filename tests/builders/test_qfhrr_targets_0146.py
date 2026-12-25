"""Order 0146, item 3: the targets builder's positions pass. A mention's predicting token is the one before its
first token, in the shard's own numbering; a doc that differs from 0109's is left out; a shard that differs from
the tokenizer's ids stops the build; the split follows 0109's tail and the seeded hash."""
from __future__ import annotations

import json
import pathlib
import re
import sys
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import entity_lines_0109 as L  # noqa: E402
import qfhrr_targets_0146 as T  # noqa: E402

EOS = 9


class Words:
    """A stand-in tokenizer: one token a word with its leading space (as byte-level BPE does), ids by a fixed table."""

    def __init__(self):
        self.vocab = {}

    def token_to_id(self, t):
        return EOS if t == "</s>" else None

    def encode_batch(self, docs, add_special_tokens=False):
        out = []
        for d in docs:
            ms = list(re.finditer(r"\s*\S+", d))
            ids = [self.vocab.setdefault(m.group(), 100 + len(self.vocab)) for m in ms]
            out.append(SimpleNamespace(ids=ids, offsets=[(m.start(), m.end()) for m in ms]))
        return out


def _build(tmp_path, docs: dict, tamper=None):
    """0109's layout: ``_buckets/<b>.jsonl`` and ``entities.u32``; our spans in ``_spans``."""
    shard, tmp = tmp_path / "shard", tmp_path / "out" / "_spans"
    (shard / "_buckets").mkdir(parents=True)
    tmp.mkdir(parents=True)
    by = {b: [] for b in T.ORDER}
    for qid, (doc, sp) in docs.items():
        h = L.key(qid)
        by[h[:2]].append({"h": h, "id": qid, "doc": doc, "sp": sp})
    tk, ids = Words(), []
    for b in T.ORDER:
        rows = sorted(by[b], key=lambda r: r["h"])
        with open(shard / "_buckets" / f"{b}.jsonl", "w", encoding="utf-8") as f, \
                open(tmp / f"{b}.jsonl", "w", encoding="utf-8") as g:
            for r in rows:
                f.write(json.dumps({"h": r["h"], "id": r["id"], "doc": r["doc"]}) + "\n")
                mine = tamper(r["doc"]) if tamper else r["doc"]
                g.write(json.dumps({"h": r["h"], "id": r["id"], "d": T.doc_hash(mine), "sp": r["sp"]}) + "\n")
                ids += tk.encode_batch([r["doc"]])[0].ids + [EOS]
    np.asarray(ids, np.uint32).tofile(shard / "entities.u32")
    return shard, tmp, tk, np.asarray(ids)


DOCS = {"Q7": ("Ada Lovelace — mathematician · born in: London", [[0, 3, 7, 0, 255], [39, 45, 84, 4, 3]]),
        "Q8": ("Paris — capital · country: France", [[0, 5, 8, 0, 255], [27, 33, 142, 4, 1]]),
        "Q9": ("Gauss · field: mathematics", [[0, 5, 9, 0, 255], [15, 26, 395, 4, 9]])}


def test_each_mention_is_read_from_the_token_before_its_first_token(tmp_path):
    shard, tmp, tk, ids = _build(tmp_path, DOCS)
    out = tmp.parent
    n = T.pass_positions(shard, tmp, out, tk, check=True)
    pos = np.fromfile(out / "entities.qfhrr.pos.u32", np.uint32)
    qid = np.fromfile(out / "entities.qfhrr.qid.u32", np.uint32)
    ln = np.fromfile(out / "entities.qfhrr.len.u8", np.uint8)
    assert n["docs"] == 3 and n["doc_differs"] == 0 and n["tokens"] == len(ids)
    words = {v: k for k, v in tk.vocab.items()}
    said = {int(q): "".join(words[int(t)] for t in ids[p + 1:p + 1 + k]).strip() for p, q, k in zip(pos, qid, ln)}
    assert said[84] == "London" and said[142] == "France" and said[395] == "mathematics" and said[8] == "Paris"
    assert n["kept"] + n["no_token_before"] == 6 and n["no_token_before"] == 1     # the shard's first doc's head
    for p in pos[np.isin(qid, [7, 8, 9])]:
        assert ids[p] == EOS                                                       # a head is read from </s>
    prop = np.fromfile(out / "entities.qfhrr.prop.u8", np.uint8)                 # arm B: the fact's property
    subj = np.fromfile(out / "entities.qfhrr.subj.u32", np.uint32)               # and its doc's entity
    rows = {(int(q), int(s)): int(r) for q, s, r in zip(qid, subj, prop)}
    assert rows[(84, 7)] == 3 and rows[(142, 8)] == 1 and rows[(395, 9)] == 9 and rows[(8, 8)] == 255


def test_a_doc_that_differs_from_0109s_is_left_out_and_a_differing_shard_stops_the_build(tmp_path):
    shard, tmp, tk, ids = _build(tmp_path, DOCS, tamper=lambda d: d + "!")
    n = T.pass_positions(shard, tmp, tmp.parent, tk, check=True)
    assert n["doc_differs"] == 3 and n["kept"] == 0
    bad = ids.copy()
    bad[2] += 1
    bad.astype(np.uint32).tofile(shard / "entities.u32")
    with pytest.raises(SystemExit, match="differ"):
        T.pass_positions(shard, tmp, tmp.parent, tk, check=True)


def test_a_mention_glued_to_the_character_before_it_is_not_aligned():
    offs = [(0, 5), (5, 12)]                                     # "Paris" ",France": "," is glued to "France"
    ends = [e for _, e in offs]
    assert T.first_token(offs, ends, "Paris,France", 6) is None
    assert T.first_token(offs, ends, "Paris France", 6) == 1     # a space before it is fine


def test_the_split_follows_0109s_tail_and_the_seeded_hash():
    assert T.split_of("3f", "Q1") == 0
    held = [T.split_of(L.HELD, f"Q{i}") for i in range(2000)]
    assert set(held) == {1, 2} and 0.45 < held.count(1) / 2000 < 0.55
    assert held == [T.split_of(L.HELD, f"Q{i}") for i in range(2000)]


def test_the_pool_marks_a_held_out_text_that_names_several_items(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    q = np.array([5, 6, 5, 7, 8, 8], np.uint32)                  # "Paris" names 5 and 6; "Lyon" only 8
    lab = np.array([1, 1, 1, 2, 3, 3], np.uint64)
    split = np.array([0, 0, 2, 2, 1, 2], np.uint8)
    subj = np.array([5, 5, 7, 7, 8, 9], np.uint32)               # 9 has no mention of its own: no pool index
    for name, a in (("qid.u32", q), ("lab.u64", lab), ("split.u8", split), ("subj.u32", subj)):
        a.tofile(out / f"entities.qfhrr.{name}")
    n = T.pass_pool(out)
    assert np.fromfile(out / "entities.qfhrr.subj.i32", np.int32).tolist() == [0, 0, 2, 2, 3, -1]
    assert n["subject_not_in_pool"] == 1
    shared = np.fromfile(out / "entities.qfhrr.shared.u8", np.uint8)
    assert shared.tolist() == [0, 0, 1, 0, 0, 0] and n["shared_label_mentions"] == 1
    assert n["pool"] == 4 and n["seen"] == 2                     # 5 and 6 are targets in train mentions
    item = np.fromfile(out / "entities.qfhrr.item.i32", np.int32)
    assert item.tolist() == [0, 1, 0, 2, 3, 3]
    assert np.fromfile(out / "pool.codes.u8", np.uint8).reshape(-1, 80).shape == (4, 80)


def test_arm_bs_pool_is_each_stated_facts_entity_and_object_counted_once(tmp_path, monkeypatch):
    said = {"Q7": ("Ada · born in: London", [(0, 3, "Q7", 0), (16, 22, "Q84", 4)]),
            "Q8": ("Paris · country: France", [(0, 5, "Q8", 0), (17, 23, "Q142", 4), (17, 23, "Q84", 5)]),
            "Q9": ("Gauss", [(0, 5, "Q9", 0)]),                     # no stated fact: not in the pool
            "Q10": ("", [])}
    monkeypatch.setattr(T.S, "doc_spans_props", lambda ent: (*said[ent["id"]], [0] * len(said[ent["id"]][1])))
    src = tmp_path / "store.jsonl"
    src.write_text("".join(json.dumps({"id": q}) + "\n" for q in said), encoding="utf-8")
    (tmp_path / "spans").mkdir()
    n = T.pass_spans(str(src), tmp_path / "spans", 0)
    assert n["fact_pool"] == 4 and n["with_a_doc"] == 3 and n["mentions"] == 6     # Q7, Q8, Q84, Q142
