"""Order 0144, step 3 (Cowork, 2026-12-26 01:49): 0109's entity lines get a world a document. A fictional entity's
document is fiction and loses its ``reality:<Era>`` spans, staged as dropped tokens; the shard's order is rebuilt from
0109's buckets and checked against the shard. The staged shard passes the check: no fiction document holds a reality
marker.

A byte-level BPE trained here, synthetic entities: no store, no private file.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import entity_worlds_0144 as E  # noqa: E402
import world_lines_0144 as W  # noqa: E402

DOT = "\u00b7"
DOCS = {
    "Q1": f"Oslo Gate {DOT} street in Oslo {DOT} reality:Modern {DOT} 1838 {DOT} country: Norway",
    "Q2": f"Captain Nemo {DOT} character {DOT} reality:Modern {DOT} 1870 {DOT} author: Verne\n"
          f"Capitaine Nemo {DOT} personnage {DOT} reality:Modern {DOT} 1870",
    "Q3": f"Mister Hyde {DOT} character {DOT} author: Stevenson",
    "Q4": f"Old Bridge {DOT} bridge {DOT} reality:MiddleAges {DOT} reality:EarlyModern {DOT} 1340\u20131520",
    "Q5": f"Lady Morgan {DOT} legend {DOT} reality:MiddleAges {DOT} reality:EarlyModern {DOT} 1300\u20131600",
}
FICTION = {"Q2", "Q3", "Q5"}


def _tk(path):
    tokenizers = pytest.importorskip("tokenizers")
    tk = tokenizers.Tokenizer(tokenizers.models.BPE(unk_token=None))
    tk.pre_tokenizer = tokenizers.pre_tokenizers.ByteLevel(add_prefix_space=False)
    tk.decoder = tokenizers.decoders.ByteLevel()
    trainer = tokenizers.trainers.BpeTrainer(vocab_size=400, special_tokens=["</s>"],
                                             initial_alphabet=tokenizers.pre_tokenizers.ByteLevel.alphabet())
    tk.train_from_iterator(list(DOCS.values()) * 20, trainer)
    tk.save(str(path))
    return tokenizers.Tokenizer.from_file(str(path))


def _build(tmp_path, tk, shuffle=False):
    """0109's buckets and its shard, as `entity_lines_0109.main` writes them (a repeat in a bucket dropped)."""
    b = tmp_path / "_buckets"
    b.mkdir()
    rows = {}
    for q, d in DOCS.items():
        h = hashlib.sha256(f"0109:entity:{q}".encode()).hexdigest()
        rows.setdefault(h[:2], []).append({"h": h, "id": q, "doc": d, "era": ""})
    rows[next(iter(rows))].append(dict(rows[next(iter(rows))][0]))              # a resumed pass's repeat
    for k in range(256):
        with open(b / f"{k:02x}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.get(f"{k:02x}", []))
    seq = [q for _i, q, _raw in E.order(str(b))]
    if shuffle:
        seq = seq[::-1]
    eos = tk.token_to_id("</s>")
    ids = [x for q in seq for x in tk.encode(DOCS[q], add_special_tokens=False).ids + [eos]]
    np.asarray(ids, np.uint32).tofile(tmp_path / "entities.u32")
    return str(b), str(tmp_path / "entities.u32"), seq, eos


def test_the_order_is_the_shards_and_each_document_once(tmp_path):
    tk = _tk(tmp_path / "tk.json")
    b, _shard, seq, _eos = _build(tmp_path, tk)
    assert sorted(seq) == sorted(DOCS) and len(seq) == len(DOCS)
    keys = [hashlib.sha256(f"0109:entity:{q}".encode()).hexdigest() for q in seq]
    held = [k for k in keys if k.startswith("00")]
    assert keys[:len(keys) - len(held)] == sorted(k for k in keys if not k.startswith("00"))


def test_fiction_is_tagged_and_its_reality_spans_are_cut(tmp_path):
    tk = _tk(tmp_path / "tk.json")
    b, shard, seq, eos = _build(tmp_path, tk)
    worlds, drop, n, fic = E.plan(b, shard, FICTION, tk, eos, every=1)
    assert [W.NAMES[w] for w in worlds] == ["fiction" if q in FICTION else "reality" for q in seq]
    assert sorted(fic) == sorted(FICTION) and n["fiction"] == 3 and n["docs"] == 5
    assert n["fiction_with_reality"] == 2 and n["reality_spans_cut"] == 4        # Q2's two lines, Q5's two eras
    assert n["checked"] == n["checked_same"] == 5
    lines = {w: np.asarray(tk.encode(W.LINES[w], add_special_tokens=False).ids, np.uint32) for w in W.NAMES}
    starts = W.insert_by_doc(shard, tmp_path / "staged.u32", worlds, lines, eos, drop=drop)
    decode = lambda ids: tk.decode(ids)  # noqa: E731
    got = W.verify_by_doc(tmp_path / "staged.u32", worlds, eos, lines, decode=decode)
    assert got["ok"] and got["banned"] == 0 and got["docs"] == 5
    staged = np.fromfile(tmp_path / "staged.u32", np.uint32)
    heads = np.concatenate([[0], np.flatnonzero(staged == eos)[:-1] + 1])
    for i, q in enumerate(seq):
        text = tk.decode(staged[heads[i]:].tolist()[:list(staged[heads[i]:]).index(eos)])
        want = W.LINES[W.NAMES[worlds[i]]] + (E.SPAN.sub("", DOCS[q]) if q in FICTION else DOCS[q])
        assert text == want
    old = np.fromfile(shard, np.uint32)
    kept = np.array([p for p in range(len(old)) if not any(a <= p < c for a, c in drop)])
    assert np.array_equal(staged[W.move(kept, starts, worlds, lines, drop)], old[kept])


def test_a_shard_in_another_order_stops_the_plan(tmp_path):
    tk = _tk(tmp_path / "tk.json")
    b, shard, _seq, eos = _build(tmp_path, tk, shuffle=True)
    with pytest.raises(ValueError):
        E.plan(b, shard, FICTION, tk, eos, every=1)


def test_a_span_not_on_token_edges_is_refused():
    class Enc:
        def __init__(self, s):
            self.ids = [ord(c) for c in s.replace("A " + DOT, "@")]   # the span's start merged with the text before
    assert E.spans(f"A {DOT} reality:Modern {DOT} 1900", Enc) is None
