"""Order 0144's facts read (``validation/read_0144_facts.py``): the numbers it reports are the ones it claims.

- AUROC is the pairwise share of shown answers above never-shown ones, ties counted half;
- "exact" is greedy decoding's answer: every value token the top one, from the same forward as the probability;
- the value's log-probability is the chain of its tokens' log-probabilities, each from the prefix before it;
- right padding in a batch changes no row; a value whose prompt does not tokenize as its prefix is left out;
- the groups: cross-language rows apart, AUROC within a language, never-shown facts counted by language.
The end-to-end case imports the trainer (``export_base.load_trunk``): under the card's lock.
"""
from __future__ import annotations

import itertools
import json
import os
import random
import sys

import pytest
import torch
import torch.nn.functional as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "validation"))

import read_0144_facts as R  # noqa: E402
from cubbyllm.model.build import build_model  # noqa: E402

META = {"ctx": 6, "slots": 3, "gen_basis": 3, "gen_rank": 2, "attn_every": 3, "anchor_every": 3, "highway": "off",
        "conv": 4, "out_gate": "silu", "ffn_mult": 3, "tie_embed": True, "mem_every": 0,
        "D": 16, "L": 7, "heads": 4, "kv_heads": 2, "window": 4, "anchor_window": 8, "vocab": 40, "vocab_real": 40}


@pytest.fixture(scope="module")
def model():
    torch.manual_seed(0)
    m = build_model(dict(META), "cpu")
    with torch.no_grad():
        for p in list(m.parameters()) + list(m.context_source.parameters()):
            p.copy_(torch.randn_like(p) * 0.5)
    return m


def test_auroc_is_the_pairwise_share_with_ties_half():
    rng = random.Random(3)
    for _ in range(20):
        pos = [rng.choice([0.0, 0.5, 1.0, 1.5, 2.0]) for _ in range(rng.randint(1, 9))]
        neg = [rng.choice([0.0, 0.5, 1.0, 1.5]) for _ in range(rng.randint(1, 9))]
        want = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p, n in itertools.product(pos, neg))
        assert R.auroc(pos, neg) == pytest.approx(want / (len(pos) * len(neg)))
    assert R.auroc([1.0], []) is None and R.auroc([], [1.0]) is None


def _greedy(model, ids: list[int], k: int) -> list[int]:
    out = list(ids)
    with torch.no_grad():
        for _ in range(k):
            out.append(int(model.forward(torch.tensor([out])).float()[0, -1].argmax()))
    return out[len(ids):]


def test_exact_is_greedy_and_the_probability_is_the_chain(model):
    rng = random.Random(5)
    rows, want = [], []
    for i in range(12):
        prompt = [rng.randrange(1, 40) for _ in range(rng.randint(3, 9))]
        value = _greedy(model, prompt, rng.randint(1, 4))
        if i % 2:                                         # every other row: its last token not the top one
            value[-1] = (value[-1] + 1 + rng.randrange(38)) % 40
        ids = prompt + value
        chain = 0.0
        with torch.no_grad():
            for j in range(len(prompt), len(ids)):
                chain += float(F.log_softmax(model.forward(torch.tensor([ids[:j]])).float()[0, -1], -1)[ids[j]])
        rows.append((ids, len(prompt)))
        want.append((value == _greedy(model, prompt, len(value)), chain))
    got = R.score(model, rows, batch=5)
    for (ex, lp), (wex, wlp) in zip(got, want):
        assert ex == wex
        assert lp == pytest.approx(wlp, abs=1e-4)
    assert [g[0] for g in got] == [True, False] * 6
    one = R.score(model, rows, batch=1)                   # right padding in a batch changes no row
    assert [g[0] for g in one] == [g[0] for g in got]
    assert [g[1] for g in one] == pytest.approx([g[1] for g in got], abs=1e-4)


def test_a_value_that_merges_into_its_prompt_is_left_out():
    chars = lambda s: [ord(c) for c in s]  # noqa: E731
    ids, at = R.encode({"prompt": "the capital is ", "value": "Paris"}, chars, [1, 2])
    assert ids == [1, 2] + chars("the capital is Paris") and at == 2 + len("the capital is")
    merge = lambda s: [hash(s) % 997]                     # the whole text one token: never a continuation  # noqa: E731
    assert R.encode({"prompt": "a b ", "value": "c"}, merge, []) is None


def test_the_groups_keep_cross_language_apart_and_read_auroc_within_a_language():
    qs = [{"shown": ["en"], "lang": "en", "tier": 30, "kind": "place"},
          {"shown": ["en"], "lang": "fr", "tier": 30, "kind": "place"},
          {"shown": ["en", "fr"], "lang": "fr", "tier": 100, "kind": "person"},
          {"shown": [], "lang": "en", "tier": None, "kind": "place"},
          {"shown": [], "lang": "fr", "tier": None, "kind": "person"}]
    got = [(True, -1.0), (False, -5.0), (True, -2.0), (False, -3.0), (False, -4.0)]
    g = R.summarize(qs, got)
    assert g["all"]["n"] == 3 and g["all"]["exact"] == pytest.approx(2 / 3, abs=1e-4)   # rounded to 4 places
    assert g["cross/fr"]["n"] == 1 and g["cross/fr"]["exact"] == 0.0
    assert g["same/en"]["n"] == 1 and g["same/fr"]["n"] == 1
    assert g["tier/30"]["auroc"] == {"en": 1.0, "fr": 0.0}   # -1 above -3 (en); -5 below -4 (fr)
    assert g["tier/100"]["auroc"] == {"fr": 1.0}
    assert g["never_shown"] == {"en": 1, "fr": 1}


def test_a_kinds_row_reads_against_the_never_shown_of_that_kind():
    qs = [{"shown": ["en"], "lang": "en", "tier": 30, "kind": "taxon"},
          {"shown": ["en"], "lang": "en", "tier": 30, "kind": "place"},
          {"shown": [], "lang": "en", "tier": None, "kind": "taxon"},
          {"shown": [], "lang": "en", "tier": None, "kind": "place"}]
    got = [(False, -9.0), (False, -2.0), (False, -10.0), (False, -1.0)]   # taxa's answers are long: all far down
    g = R.summarize(qs, got)
    assert g["kind/taxon"]["auroc"] == {"en": 1.0} and g["kind/place"]["auroc"] == {"en": 0.0}
    assert g["all"]["auroc"] == {"en": 0.5} and g["never_shown"] == {"en": 2}


def test_the_realized_groups_bin_each_facts_drawn_count():
    qs = [{"fact": "Q1:0", "shown": ["en", "fr"], "lang": "en", "tier": 30, "kind": "place"},
          {"fact": "Q2:0", "shown": ["en"], "lang": "en", "tier": 100, "kind": "place"},
          {"fact": "Q3:0", "shown": ["fr"], "lang": "fr", "tier": 100, "kind": "place"},
          {"fact": "Q4:0", "shown": [], "lang": "en", "tier": None, "kind": "place"}]
    got = [(True, -1.0), (False, -2.0), (True, -3.0), (False, -4.0)]
    seen = {"Q1:0": {"en": 14, "fr": 13}, "Q2:0": {"en": 171, "fr": 0}, "Q3:0": {"en": 0, "fr": 99}}
    g = R.summarize(qs, got, seen)
    assert g["realized/020"]["n"] == 1 and g["realized/150+"]["n"] == 1 and g["realized/090"]["n"] == 1
    assert not any(k.startswith("realized") for k in R.summarize(qs, got))
    assert [R.realized_bin(n) for n in (0, 9, 10, 149, 150, 400)] == ["000", "000", "010", "140", "150+", "150+"]


def test_a_sample_keeps_whole_facts():
    qs = [{"fact": f"Q{i // 4}:0", "lang": "en" if i % 2 else "fr"} for i in range(400)]
    got = R.sample(qs, 10)
    assert len({q["fact"] for q in got}) == 10 and len(got) == 40 and got == R.sample(qs, 10)
    assert R.sample(qs, 0) is qs


def test_the_read_end_to_end_on_a_trainer_checkpoint(tmp_path, model):
    tokenizers = pytest.importorskip("tokenizers")
    import train_base
    chars = "abcdefghijklmnopqrstuvwxyz :\n?"
    tk = tokenizers.Tokenizer(tokenizers.models.WordLevel({c: i for i, c in enumerate(chars)}, unk_token="?"))
    tk.pre_tokenizer = tokenizers.pre_tokenizers.Split(tokenizers.Regex(r"[\s\S]"), behavior="isolated")
    tk.add_special_tokens(["</s>"])
    tk.save(str(tmp_path / "tk.json"))
    ck = train_base.payload(model, None, 3, dict(META), {"steps": 3}, {"tokens_seen": 99})
    ck.pop("opt")
    torch.save(ck, tmp_path / "base_final.pt")
    rows = [{"fact": i, "prompt": "the capital of x is ", "value": v, "lang": lang, "shown": shown,
             "tier": tier, "kind": "place"}
            for i, (v, lang, shown, tier) in enumerate([("paris", "en", ["en"], 30), ("rome", "fr", ["en"], 60),
                                                        ("oslo", "en", [], None), ("bern", "fr", [], None)])]
    (tmp_path / "q.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    out = tmp_path / "read.json"
    assert R.main(["--ckpt", str(tmp_path / "base_final.pt"), "--tokenizer", str(tmp_path / "tk.json"),
                   "--questions", str(tmp_path / "q.jsonl"), "--out", str(out), "--threads", "1"]) == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["read"] == 4 and doc["left_out_boundary"] == 0 and doc["left_out_head"] is None
    assert doc["groups"]["all"]["n"] == 2 and doc["groups"]["never_shown"] == {"en": 1, "fr": 1}
    assert doc["groups"]["cross/fr"]["n"] == 1
