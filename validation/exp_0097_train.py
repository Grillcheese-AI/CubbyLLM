"""exp_0097_train -- order 0097, stage 1: the SNN input's readouts, fit on train-side turns only.

``--label``: the train-side user turns, each labelled by today's router (the served boot, ``BrainRoute.route``'s
``needs_facts``, with the fact rule ``CB_FACT_KINDS=1`` on; ``CB_SNN_INPUT`` off). The sources, human-written or
rule-written, never a Claude-written turn, each its train split only:
- Topical-Chat's user lines, pool ``rows`` (``talk_lines/user_lines_topical_chat.jsonl``; 0079's held pool is not read);
- WebQuestions' train questions and Natural Questions' train questions (``$CUBBY_DATASETS/webquestions``);
- the gen-3 record's rule-written questions, split ``train`` (``gen3_free_text.jsonl``, task ``plan``; the first line);
- GoEmotions' train comments (``hf/goemotions_train.parquet`` beside the data root; people's Reddit comments);
- French, written by people (Cowork, 2026-12-05): OASST2's train prompts with ``lang == "fr"`` and ``role ==
  "prompter"`` (never a reply); DiaBLa's French speakers' own turns (``original_text``, never the machine translation);
  Mintaka's train questions in French (people's translations; its dev and test are other reads').
Not taken: GoEmotions machine-translated into French (neither people's nor a rule's). ``LICENCES`` holds each
source's licence as recorded on this machine. ``--fit <arm>``: for W or T (``--dense``: its control with no neurons), the currents of every labelled
turn; the offset calibrated on ``--calib`` turns so 2% of the (piece, neuron) pairs fire; the readout fit on 80%
(seeded) and its line drawn on the other 20% (``--agree`` of the turns above it agree with the teacher); saved where
the served brain reads it (``$CUBBY_MODELS/snn_input/readout_<arm>[_dense].npz``). T reads the 450M's talk state on
the card.

  <python> validation/exp_0097_train.py --label
  <python> validation/exp_0097_train.py --fit w [--dense]
  <grilly2's python> validation/exp_0097_train.py --states [--chunks 4]   (the card; again until none is left)
  <python> validation/exp_0097_train.py --fit t [--dense]

Rows: ``validation/logs/_exp_0097_train.rows.jsonl`` (untracked: the turns' text). Summary:
``validation/logs/exp_0097_train_<date>.json`` (numbers only).

Wired: STANDALONE (order 0097).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import random
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
ROWS = LOGS / "_exp_0097_train.rows.jsonl"
DROPPED: dict[str, int] = {}
CAPS = {"topical-chat": 4000, "webquestions": 1000, "nq": 1000, "gen3-rule": 1000, "goemotions": 1500,
        "oasst2-fr": 1500, "diabla-fr": 1500, "mintaka-fr": 1000}
LICENCES = {"topical-chat": "CDLA-Sharing-1.0 (Amazon's Topical-Chat)", "webquestions": "CC BY 4.0",
            "nq": "CC BY-SA 3.0", "gen3-rule": "CubbyLLM's own rule-written questions over Wikidata (CC0 facts)",
            "goemotions": "Apache-2.0 (its Hugging Face card: the licence of the GitHub repository that holds the "
                          "data; read by Cowork 2026-12-05; 0019's CC BY 4.0 has no source)",
            "oasst2-fr": "Apache-2.0 (order 0010)", "mintaka-fr": "CC BY 4.0 (its LICENCE.txt)",
            "diabla-fr": "CC BY-SA 4.0 (its Hugging Face card and its GitHub repository; read by Cowork "
                         "2026-12-05; nothing here redistributes its text)"}


def sources(seed: int) -> list[dict]:
    """The train-side turns, ``CAPS`` from each (seeded sample), in a seeded order."""
    import pyarrow.parquet as pq
    from cubbyllm.local_paths import data_dir, expand
    rng = random.Random(seed)
    out: dict[str, list[str]] = {}
    tc = [json.loads(x) for x in (pathlib.Path(data_dir("talk_lines")) / "user_lines_topical_chat.jsonl").open(encoding="utf-8")]
    out["topical-chat"] = [r["text"] for r in tc if r.get("pool") == "rows" and r.get("split") == "train" and not r.get("sensitive")]
    wq = pathlib.Path(expand("$CUBBY_DATASETS")) / "webquestions"
    out["webquestions"] = [r["question"] for r in pq.read_table(wq / "train.parquet").to_pylist()]
    out["nq"] = [r["question"] for r in pq.read_table(wq / "nq_train.parquet").to_pylist()]
    g3 = [json.loads(x) for x in open(data_dir("gen3_free_text.jsonl"), encoding="utf-8")]
    out["gen3-rule"] = [r["prompt"].split("\n", 1)[0] for r in g3 if r["task"] == "plan" and r["split"] == "train"]
    hf = pathlib.Path(data_dir()).parent / "hf"
    out["goemotions"] = pq.read_table(hf / "goemotions_train.parquet", columns=["text"]).column("text").to_pylist()
    oa = pq.read_table(hf / "oasst2_train.parquet", columns=["text", "role", "lang"]).to_pylist()
    out["oasst2-fr"] = [r["text"] for r in oa if r["lang"] == "fr" and r["role"] == "prompter"]
    dia = json.load(open(hf / "diabla" / "all-dialogues.json", encoding="utf-8"))
    out["diabla-fr"] = [u["original_text"] for d in dia.values() for u in d["utterances"].values()
                        if u.get("language") == "french"]
    from retrieval_sets.common import raw_dir
    mk = json.load(open(pathlib.Path(raw_dir("mintaka")) / "mintaka_train.json", encoding="utf-8"))
    out["mintaka-fr"] = [r["translations"]["fr"] for r in mk if r.get("translations", {}).get("fr")]
    rows, seen, never = [], set(), _never()
    DROPPED.clear()
    for src in CAPS:
        pool = sorted(set(t.strip() for t in out[src] if t and t.strip()))
        DROPPED[src] = sum(_norm(t) in never for t in pool)       # a held turn's twin never trains (Cowork, 12-05)
        pool = [t for t in pool if _norm(t) not in never]
        for t in rng.sample(pool, min(CAPS[src], len(pool))):
            if t not in seen:
                seen.add(t)
                rows.append({"source": src, "text": t})
    rng.shuffle(rows)
    return rows


def _norm(text: str) -> str:
    """Cowork's fold for the never-list: case, punctuation (an apostrophe kept, a curly one made straight), spacing."""
    import re
    return " ".join(re.sub(r"[^\w\s']|_", " ", text.lower().replace("’", "'")).split())


def _never() -> set:
    from cubbyllm.local_paths import data_dir
    return {x.strip() for x in open(data_dir("routing_0097_held") / "routing_never.txt", encoding="utf-8") if x.strip()}


def never_check(rows: list[dict]) -> dict:
    """No train turn, folded, is in the held set's never-list (``routing_0097_held/routing_never.txt``); asserted.
    ``sources`` leaves such lines out of each pool first; ``DROPPED`` counts them by source."""
    never = _never()
    hit = sum(_norm(r["text"]) in never for r in rows)
    assert hit == 0, f"{hit} train turns are in the held routing set's never-list"
    return {"never_list": len(never), "train_turns_in_it": hit, "left_out_of_the_pools": dict(DROPPED)}


def label(a) -> dict:
    from exp_0092_serving import boot
    os.environ.pop("CB_SNN_INPUT", None)
    rows = sources(a.seed)
    checked = never_check(rows)
    cache = LOGS / f"_0097_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    brain, boot_s, _ = boot(argparse.Namespace(arm="off", web="off"), cache)
    os.environ["CB_FACT_KINDS"] = "1"                    # the fact rule on (the order's teacher)
    with ROWS.open("w", encoding="utf-8") as f:
        for i, r in enumerate(rows):
            brain.lookup_offer = None
            got = brain.route(r["text"])
            r.update(facts=bool(got.get("needs_facts")), cortex=got.get("cortex"), why=got.get("why"))
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            if i % 1000 == 0:
                print(i, flush=True)
    by = {s: {"turns": sum(r["source"] == s for r in rows), "facts": sum(r["facts"] for r in rows if r["source"] == s)}
          for s in CAPS}
    return {"label": {"turns": len(rows), "facts": sum(r["facts"] for r in rows), "by_source": by,
                      "boot_s": round(boot_s, 1), "teacher": "BrainRoute.route needs_facts, served preset + CB_FACT_KINDS=1",
                      "licences": LICENCES,
                      "not_taken": {"goemotions_multi_train": "GoEmotions machine-translated into French"}, **checked}}


STATES = LOGS / "_exp_0097_states"
CHUNK = 500


def _trunk():
    """The served talk seat's trunk: the base and the talk adapter the preset loads."""
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.local_paths import expand
    m = expand("$CUBBY_MODELS")
    return Cubby450mTrunk(f"{m}/base450m_cont/grilly", f"{m}/base450m_cont/grilly/tokenizer.json",
                          {"talk": f"{m}/base450m_cont/talk_v3a"})


def _ids(tok, text: str, keep: int = 256) -> list:
    return tok.encode(text or "").ids[-keep:]                 # TextT's rule: the last 256 tokens


def states(a) -> dict:
    """``--states``: the talk state at every token of each labelled turn, ``CHUNK`` turns a file (the card's work,
    in short runs: ``--chunks`` files a call, resumable); then ``--fit t`` reads them on the CPU."""
    import numpy as np
    rows = [json.loads(x) for x in ROWS.open(encoding="utf-8")]
    trunk, made, ms = _trunk(), 0, []
    STATES.mkdir(exist_ok=True)
    for c in range(0, len(rows), CHUNK):
        f = STATES / f"chunk_{c // CHUNK:03d}.npz"
        if f.exists():
            continue
        if made >= a.chunks:
            break
        out = {}
        for j, r in enumerate(rows[c:c + CHUNK]):
            ids = _ids(trunk.tokenizer, r["text"])
            t0 = time.perf_counter()
            out[f"h{j}"] = np.asarray(trunk.hidden("talk", ids), np.float32) if ids else np.zeros((0, 1), np.float32)
            ms.append(1000 * (time.perf_counter() - t0))
        np.savez(f, **out)
        made += 1
        print(f.name, flush=True)
    left = sum(not (STATES / f"chunk_{c // CHUNK:03d}.npz").exists() for c in range(0, len(rows), CHUNK))
    return {"states": {"chunks_made": made, "chunks_left": left,
                       "hidden_ms_per_turn_median": round(float(np.median(ms)), 2) if ms else None}}


class _Stored:
    """The trunk as ``TextT`` reads it, from the stored states (CPU): the tokenizer, and ``hidden`` by the ids."""

    def __init__(self, rows: list[dict]) -> None:
        import numpy as np
        from tokenizers import Tokenizer
        from cubbyllm.local_paths import expand
        self.tokenizer = Tokenizer.from_file(expand("$CUBBY_MODELS") + "/base450m_cont/grilly/tokenizer.json")
        self.H = {}
        for c in range(0, len(rows), CHUNK):
            z = np.load(STATES / f"chunk_{c // CHUNK:03d}.npz")
            for j, r in enumerate(rows[c:c + CHUNK]):
                self.H[tuple(_ids(self.tokenizer, r["text"]))] = z[f"h{j}"]

    def hidden(self, role: str, ids: list):
        return self.H[tuple(ids)]


def senses(arm: str, n: int, rows: list[dict]):
    """The sense for an arm, built as the served brain builds it (``snn.inlet.build``) with no readout file; T from
    the stored states."""
    from cubbyllm.snn import afferent as A
    if arm == "w":
        from cubbyllm.worlds.fact_pool import V4_TABLE
        from cubbyllm.worlds.fast_words import FastWordEncoder
        return A.TextW(FastWordEncoder.from_npz(str(V4_TABLE)), neurons=n, seed=97)
    return A.TextT(_Stored(rows), role="talk", neurons=n, seed=0)


def fit(a) -> dict:
    import numpy as np
    from cubbyllm.selfimprove.fastlearn import Settings
    from cubbyllm.snn import afferent as A
    from cubbyllm.snn.inlet import readout_path
    from cubbyllm.snn.readout import Readout
    rows = [json.loads(x) for x in ROWS.open(encoding="utf-8")]
    checked = never_check(rows)
    sense = senses(a.fit, a.neurons, rows)
    nrn = A.Neurons(Settings(neurons=a.neurons), dense=a.dense)
    rng = random.Random(a.seed)
    calib = rng.sample(range(len(rows)), min(a.calib, len(rows)))
    share = nrn.calibrate([sense.current(rows[i]["text"]).rows for i in calib])
    X, cur_ms, run_ms = [], 0.0, 0.0                      # one turn at a time: T's currents would not fit in memory
    for r in rows:
        t0 = time.perf_counter()
        c = sense.current(r["text"]).rows
        t1 = time.perf_counter()
        X.append(A.features(nrn.run(c)))
        cur_ms, run_ms = cur_ms + (t1 - t0), run_ms + (time.perf_counter() - t1)
    X = np.stack(X)
    cur_ms, run_ms = 1000 * cur_ms / len(rows), 1000 * run_ms / len(rows)
    y = np.array([r["facts"] for r in rows], np.float32)
    idx = list(range(len(rows)))
    rng.shuffle(idx)
    cut = int(0.8 * len(idx))
    tr, dev = np.array(idx[:cut]), np.array(idx[cut:])
    r = Readout.fit(X[tr], y[tr], meta={"order": "0097", "arm": a.fit, "dense": a.dense})
    line = r.set_line(X[dev], y[dev], agree=a.agree)
    z = r.logit(X[dev])
    name = a.fit + ("_dense" if a.dense else "")
    path = a.out or readout_path(name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r.save(path, sense=a.fit, offset=nrn.offset, dense=a.dense, seed=97 if a.fit == "w" else 0, neurons=a.neurons,
           role="talk")
    acts = [nrn.run(sense.current(rows[i]["text"]).rows) for i in calib[:500]] if not a.dense else []
    return {f"fit_{name}": {"turns": len(rows), "fit": int(cut), "dev": int(len(dev)), "neurons": a.neurons,
                            "offset": round(nrn.offset, 4), "calibrated_share": round(share, 4),
                            "dev_agree_all": round(float(((z > 0) == (y[dev] > 0)).mean()), 4),
                            "train_agree": round(float(((r.logit(X[tr]) > 0) == (y[tr] > 0)).mean()), 4),
                            "line": line, "current_ms_per_turn": round(cur_ms, 2), "neurons_ms_per_turn": round(run_ms, 2),
                            "spikes_per_piece_median": (float(np.median([x.sum() / max(1, len(x)) for x in acts]))
                                                        if acts else None),
                            "file": os.path.basename(path), **checked}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", action="store_true")
    ap.add_argument("--fit", choices=("w", "t"))
    ap.add_argument("--states", action="store_true")
    ap.add_argument("--chunks", type=int, default=4)
    ap.add_argument("--dense", action="store_true")
    ap.add_argument("--neurons", type=int, default=8192)
    ap.add_argument("--calib", type=int, default=1000)
    ap.add_argument("--agree", type=float, default=0.98)
    ap.add_argument("--seed", type=int, default=97)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if not (a.label or a.fit or a.states):
        ap.error("--label, --states or --fit")
    rep = label(a) if a.label else states(a) if a.states else fit(a)
    path = LOGS / f"exp_0097_train_{datetime.date.today().isoformat()}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"order": "0097"}
    old.update(rep)
    path.write_text(json.dumps(old, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1), "->", path)


if __name__ == "__main__":
    main()
