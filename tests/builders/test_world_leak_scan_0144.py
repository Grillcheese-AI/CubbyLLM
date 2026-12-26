"""Order 0144, item 5 (Cowork, 2026-12-26 01:37): the world-leak set's facts appear in no reality-tagged shard. A
candidate whose subject and value a reality text names within the window leaves; one named only far apart, or only
in an entity-line document tagged fiction, stays; a name both sides share is no evidence; a name across a chunk's
edge is found; the pick only draws from what the screen kept."""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import world_leak_0144 as L  # noqa: E402
import world_leak_scan_0144 as S  # noqa: E402

WORDS = ["<pad>", "</s>", "ann", "lee", "bob", "cid", "dot", "the", "of", "was", "a", "x"]
V = {w: i for i, w in enumerate(WORDS)}
enc = lambda s: [V[w] for w in s.split()]  # noqa: E731


def _cand(i, subj, val, pid=26, shared=()):
    names = {"subject": {"en": [subj, *shared]}, "value": {"en": [val, *shared]}}
    return {"id": f"leak:Q{i}:{pid}:Q{i + 100}", "work": i % 3, "pid": pid, "lang": "en", "tier": "before_1929",
            "subject_q": f"Q{i}",
            "subject": subj, "value": val, "value_q": f"Q{i + 100}", "names": names}


def _text(*runs):
    return np.array([V[w] for r in runs for w in r.split()], np.uint32)


CANDS = [_cand(0, "ann lee", "bob lee"), _cand(1, "cid", "dot"), _cand(2, "cid lee", "dot lee", shared=("the x",))]


def test_a_fact_named_together_leaves_and_one_named_apart_stays():
    seqs, subj, val = S.sequences(CANDS, enc)
    table = S.Table(seqs, len(WORDS))
    filler = " ".join(["x"] * 150)
    a = _text("the ann lee was a", "x x x", "bob lee of", filler, "cid", filler, "dot", "the x the x")
    for chunk in (S.CHUNK, 4, 7):                                  # names across chunk edges
        found = S.scan(a, table, chunk=chunk)
        assert S.leaks(subj, val, found, window=100) == {0}       # cid and dot 150 apart; "the x" both sides' own


def test_a_fiction_document_of_the_entity_lines_is_not_reality():
    seqs, subj, val = S.sequences(CANDS, enc)
    table = S.Table(seqs, len(WORDS))
    a = _text("ann lee x x </s>", "cid x dot </s>")
    heads = np.array([0, 5])
    worlds = np.array([0, 1])                                      # the second document is fiction
    keep = lambda p: worlds[np.searchsorted(heads, p, side="right") - 1] == 0  # noqa: E731
    assert S.leaks(subj, val, S.scan(a, table, keep), window=100) == set()
    assert S.leaks(subj, val, S.scan(a, table), window=100) == {1}


def test_the_screen_writes_only_the_kept_and_the_pick_draws_from_them(tmp_path, monkeypatch):
    cands = tmp_path / "c.jsonl"
    cands.write_text("".join(json.dumps(c) + "\n" for c in CANDS), encoding="utf-8")
    shard = tmp_path / "wiki.u32"
    _text("ann lee bob lee", " ".join(["x"] * 200)).tofile(shard)

    class Tk:
        def __init__(self, path):
            pass

        def encode(self, s, add_special_tokens=False):
            return type("E", (), {"ids": enc(s)})()

        def get_vocab_size(self):
            return len(WORDS)

        def token_to_id(self, t):
            return V.get(t)
    import tokenizers
    monkeypatch.setattr(tokenizers, "Tokenizer", type("T", (), {"from_file": staticmethod(lambda p: Tk(p))}))
    kept = tmp_path / "kept.jsonl"
    assert S.main(["--candidates", str(cands), "--tokenizer", "tk.json", "--kept", str(kept), "--shard",
                   f"wiki={shard}", "--log", str(tmp_path / "log.json")]) == 0
    ids = [json.loads(t)["id"] for t in kept.read_text(encoding="utf-8").splitlines()]
    assert ids == [CANDS[1]["id"], CANDS[2]["id"]]
    log = json.loads((tmp_path / "log.json").read_text(encoding="utf-8"))
    assert log["leaked"] == 1 and log["by_source"]["wiki"]["leaks"] == 1
    chosen = L.pick([json.loads(t) for t in kept.read_text(encoding="utf-8").splitlines()], n=5)
    assert {c["id"] for c in chosen} <= set(ids)


def test_specific_names_leave_a_lone_alias_out():
    c = {"names": {"subject": {"en": ["ann lee", "ann"]}, "value": {"en": ["bob lee", "bob", "the x"]}}}
    seqs, subj, val = S.sequences([c], enc, specific=True)
    assert sorted(seqs) == sorted([tuple(enc("ann lee")), tuple(enc("bob lee")), tuple(enc("the x"))])
    seqs, subj, val = S.sequences([c], enc)
    assert len(seqs) == 5


def test_reading_a_shard_by_chunks_finds_what_the_array_does(tmp_path):
    seqs, subj, val = S.sequences(CANDS, enc)
    table = S.Table(seqs, len(WORDS))
    a = _text("x ann lee x bob lee </s> cid x x </s>", " ".join(["x"] * 30), "dot </s> x")
    a.tofile(tmp_path / "s.u32")
    for chunk in (3, 7, S.CHUNK):
        got = S.sorted_hits(S.scan_parts(S.file_parts(str(tmp_path / "s.u32"), chunk, table.width), table))
        want = S.scan(a, table, chunk=chunk)
        assert {k: v.tolist() for k, v in got.items()} == {k: v.tolist() for k, v in want.items()}
        assert S.heads_from(str(tmp_path / "s.u32"), V["</s>"], chunk).tolist() == [0, 7, 11, 43]


def test_text_files_are_screened_apart(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "a.txt").write_text("x ann lee", encoding="utf-8")
    (tmp_path / "d" / "b.txt").write_text("bob lee x", encoding="utf-8")      # together across the two files only
    seqs, subj, val = S.sequences(CANDS, enc)
    table = S.Table(seqs, len(WORDS))
    batch = lambda ps: [enc(p) for p in ps]  # noqa: E731
    found = S.sorted_hits(S.scan_parts(S.text_parts([str(tmp_path / "d")], batch, 101), table))
    assert S.leaks(subj, val, found, window=100) == set() and S.TEXT_STATS["files"] == 2
    (tmp_path / "d" / "c.txt").write_text("ann lee bob lee", encoding="utf-8")
    found = S.sorted_hits(S.scan_parts(S.text_parts([str(tmp_path / "d")], batch, 101), table))
    assert S.leaks(subj, val, found, window=100) == {0}
