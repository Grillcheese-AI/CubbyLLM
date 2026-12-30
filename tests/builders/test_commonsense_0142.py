"""Order 0142 tests: commonsense & basic-facts shard filtering, decontamination, and held-out split."""
from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np

from validation.builders import commonsense_0142 as cs
from validation.builders import shard_0109


class _StubTokenizer:
    def token_to_id(self, tok: str) -> int:
        assert tok == "</s>"
        return 2

    def encode_batch(self, texts, add_special_tokens=False):
        return [SimpleNamespace(ids=[100 + (i % 50) for i, _ in enumerate(t.split())]) for t in texts]


def _find_ids():
    held_id = next(f"doc-{i}" for i in range(2000) if shard_0109.held(cs.SHARD, f"doc-{i}"))
    train_ids = []
    for i in range(50):
        did = f"doc-{i}"
        if not shard_0109.held(cs.SHARD, did):
            train_ids.append(did)
        if len(train_ids) == 2:
            break
    return held_id, train_ids


def test_commonsense_builder_filters_and_splits_cleanly(tmp_path, monkeypatch):
    from cubbyllm import local_paths
    monkeypatch.setattr(local_paths, "value", lambda k: str(tmp_path))
    held_id, (train_id1, train_id2) = _find_ids()
    eval_file = tmp_path / "eval.jsonl"
    eval_q = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda"
    eval_file.write_text(json.dumps({"question": eval_q}) + "\n", encoding="utf-8")

    rows = [
        {
            "id": train_id1,
            "title": "Water Cycle",
            "license": "Apache-2.0",
            "text": "Evaporation turns liquid water into vapor which rises, cools, condenses into clouds, and falls as rain.",
        },
        {
            "id": train_id2,
            "title": "Photosynthesis",
            "license": "ODC-By",
            "text": "Green plants use sunlight, water, and carbon dioxide to produce glucose and release oxygen into the air.",
        },
        {
            "id": held_id,
            "title": "Plate Tectonics",
            "license": "CC-BY-4.0",
            "text": "The outer shell of Earth is divided into rigid plates that move slowly over the ductile mantle beneath.",
        },
        {
            "id": "bad-canary",
            "license": "Apache-2.0",
            "text": f"This row embeds the benchmark canary {cs.CANARY} inside an otherwise normal science passage for testing.",
        },
        {
            "id": "bad-others",
            "license": "Apache-2.0",
            "text": "As ChatGPT by OpenAI often explains in simple terms, oceans store enormous quantities of thermal energy daily.",
        },
        {
            "id": "bad-license",
            "license": "cc-by-nc-nd-4.0",
            "text": "Sound travels as a longitudinal mechanical wave through air, water, and solid materials at different speeds.",
        },
        {
            "id": "bad-overlap",
            "license": "Apache-2.0",
            "text": f"In this passage we accidentally quote {eval_q} verbatim inside a longer explanatory text.",
        },
        {
            "id": "bad-short",
            "license": "Apache-2.0",
            "text": "Too short to keep.",
        },
        {
            "id": "bad-dup",
            "title": "Water Cycle",
            "license": "Apache-2.0",
            "text": "Evaporation turns liquid water into vapor which rises, cools, condenses into clouds, and falls as rain.",
        },
    ]

    in_path = tmp_path / "inputs.jsonl"
    in_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    tk = _StubTokenizer()
    meta = cs.build_shard([str(in_path)], out_dir, cap=100_000, tk=tk, eval_paths=[str(eval_file)], batch=2)

    assert meta["order"] == "0142"
    assert meta["shard"] == "commonsense"
    assert meta["rows"] == len(rows)
    assert meta["train_docs"] == 2
    assert meta["held_out_docs"] == 1
    assert meta["rejected"] == {
        "canary": 1,
        "others": 1,
        "license": 1,
        "short": 1,
        "overlap": 1,
        "dup": 1,
    }

    arr = np.fromfile(out_dir / "commonsense.u32", dtype=np.uint32)
    assert len(arr) == meta["train_tokens"] + meta["held_out_tokens"]
    train_seg = arr[:meta["train_tokens"]]
    held_seg = arr[meta["train_tokens"]:]
    assert int((train_seg == 2).sum()) == 2
    assert int((held_seg == 2).sum()) == 1
    assert int(train_seg[-1]) == 2
    assert int(held_seg[-1]) == 2

    saved_meta = json.loads((out_dir / "commonsense_meta.json").read_text(encoding="utf-8"))
    assert saved_meta == meta
