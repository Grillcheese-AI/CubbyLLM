"""Order 0182's probe set (``validation/pod/probes_0182.json``, Cowork's, brought in unchanged) and its loader
(``validation/gen_probe_0182.py``): the file pinned by its sha256 and its counts; the model's text in the house chat
form; the page's record; the interval widened to keep 3% and never below 500; and the trainer, on
``CB_GEN_SET``, logging the small set every ``CB_GEN`` steps and the full set at its last checkpoint, which the
dashboard's writer reads; off, no probe record."""
from __future__ import annotations

import collections
import hashlib
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
sys.path.insert(0, str(ROOT / "validation" / "pod"))

import gen_probe_0182 as G  # noqa: E402

SHA = "4fb8d62a75d1303339a79d579353b309452c7236b7e7115680c6249e839d0e73"   # Cowork, 2026-12-31 00:14
STYLES = {"chat": 8, "multi_turn": 9, "bilingual": 8, "historical": 8, "facts": 8, "instructions": 8, "maths": 12,
          "programs": 8}


def test_the_file_is_cowork_s_unchanged_with_its_counts():
    assert hashlib.sha256(pathlib.Path(G.SET).read_bytes()).hexdigest() == SHA
    d = G.load()
    ps = d["probes"]
    assert len(ps) == 69 and len({p["id"] for p in ps}) == 69
    assert dict(collections.Counter(p["style"] for p in ps)) == STYLES
    assert d["counts"] == {"full": 69, "small": 16, "by_style": STYLES}
    small = [p for p in ps if p["id"] in set(d["small"])]
    assert len(small) == 16 and collections.Counter(p["style"] for p in small) == {s: 2 for s in STYLES}
    assert all(p["turns"][-1]["who"] == "user" and p["depth"] in (2, 4, 8) for p in ps if p["style"] == "multi_turn")
    import dash_state
    assert {p["style"] for p in ps} == {s for s, _ in dash_state.STYLES}


def test_the_model_s_text_is_the_house_chat_form_ending_where_cubby_speaks():
    ps = {p["id"]: p for p in G.load()["probes"]}
    chat = ps["chat_en_01"]
    assert G.text(chat) == f"User: {chat['prompt']}\nCubby:"
    mt = ps["mt_hike_at_2"]
    lines = G.text(mt).split("\n")
    assert lines[0].startswith("User: ") and lines[1].startswith("Cubby: ") and lines[-1] == "Cubby:"
    assert len(lines) == len(mt["turns"]) + 1


def test_the_record_is_the_page_s_with_turns_and_the_reader_s_ref():
    ps = G.load()["probes"]
    mt = next(p for p in ps if p["style"] == "multi_turn")
    r = G.record(mt, " the next turn ")
    assert r["output"] == "the next turn" and r["turns"] == mt["turns"] and r["at_turn"] == mt["depth"]
    with_ref = next(p for p in ps if p.get("ref"))
    assert G.record(with_ref, "x")["ref"] == with_ref["ref"]
    import dash_state
    st = {"generations": [dict(G.record(with_ref, "x"), step=500)]}
    assert dash_state.by_style(st)[with_ref["style"]][0]["ref"] == with_ref["ref"]


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_the_interval_widens_to_keep_three_percent_and_a_full_set_between_is_left_out():
    clock, logs = Clock(), []
    pr = G.Probe(every=500, clock=clock)

    def gen(seconds):
        def run(texts):
            clock.t += seconds
            return ["out"] * len(texts)
        return run
    assert not pr.due(0, 10_000) and pr.due(500, 10_000) and pr.due(733, 733) and not pr.due(700, 10_000)
    pr.run(500, gen(1.0), logs.append)                             # the first: no interval yet
    clock.t += 5.0
    pr.run(800, gen(30.0), logs.append, "full")                    # a checkpoint's full set: not the 3%'s
    clock.t += 5.0                                                 # 500 steps of training in 10 s
    pr.run(1000, gen(1.0), logs.append)                            # 1 s of 11: 9% > 3%
    ev = [x for x in logs if x.get("event") == "gen_every"]
    assert len(ev) == 1 and ev[0]["share_pct"] == round(100 / 11, 2) and ev[0]["widened"]
    assert pr.every == 2000 and not pr.due(1500, 10_000) and pr.due(2000, 10_000)   # 1*0.97/(0.03*0.02) = 1617
    gens = [x for x in logs if "gen" in x]
    assert [(x["step"], x["set"], len(x["gen"])) for x in gens] == [(500, "small", 16), (800, "full", 69),
                                                                    (1000, "small", 16)]


def test_a_cheap_probe_keeps_its_500():
    clock, logs = Clock(), []
    pr = G.Probe(every=500, clock=clock)
    run = lambda texts: (setattr(clock, "t", clock.t + 0.1), ["o"] * len(texts))[1]   # noqa: E731
    pr.run(500, run, logs.append)
    clock.t += 100.0
    pr.run(1000, run, logs.append)
    assert pr.every == 500 and logs[-1] == {"event": "gen_every", "step": 1000, "every": 500, "share_pct": 0.1,
                                            "widened": False}


def _tokenizer(tmp):
    from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers
    tk = Tokenizer(models.BPE())
    tk.pre_tokenizer, tk.decoder = pre_tokenizers.ByteLevel(add_prefix_space=False), decoders.ByteLevel()
    tk.train_from_iterator(["User: hello there. Cubby: hi, how are you?"] * 20,
                           trainers.BpeTrainer(vocab_size=300, initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
    p = tmp / "tok.json"
    tk.save(str(p))
    return p


def test_the_trainer_logs_the_probes_on_cb_gen_set_and_none_off(tmp_path):
    import test_base_hw_0108 as H
    import dash_box
    tok = _tokenizer(tmp_path)
    rows = {}
    for arm, extra in (("on", {"CB_GEN_SET": G.SET}), ("off", {})):
        d = tmp_path / arm
        d.mkdir()
        r = H._run(d, H._corpus(d), CB_NAME=arm, CUBBY_SPM=str(tok), CB_GEN="4", CB_GEN_TOKENS="4", **extra)
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
        text = (d / "drive" / f"{arm}_metrics.jsonl").read_text(encoding="utf-8")
        rows[arm] = [json.loads(x) for x in text.splitlines()]
    on = [(x["step"], x["set"], len(x["gen"])) for x in rows["on"] if "gen" in x]
    assert on == [(4, "small", 16), (8, "small", 16), (10, "small", 16), (10, "full", 69)]
    assert not any("gen" in x or x.get("event") == "gen_every" for x in rows["off"])
    gens = dash_box.from_metrics(rows["on"])["generations"]
    assert len(gens) == 16 * 3 + 69 and {g["style"] for g in gens} == set(STYLES)
    assert all(isinstance(g["output"], str) for g in gens)
