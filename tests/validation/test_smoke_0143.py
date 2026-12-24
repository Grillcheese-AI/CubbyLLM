"""Order 0143 end-to-end subprocess smoke test: train_colab.py (fresh + resume) -> exp_needle_recall.py."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("tokenizers")

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _make_tiny_corpus(tmp_path: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers

    corpus_dir = tmp_path / "cache"
    corpus_dir.mkdir(parents=True, exist_ok=True)
    tk_path = tmp_path / "tiny_bbpe.json"

    sample = (
        "The secret access code for the north vault is 47213. "
        "Dr. Halloran's laboratory notebook is stored in room 3092. "
        "The shipment from Trieste weighed exactly 8814 kilograms. "
        "Agent Petrov's callsign during the operation was 60517. "
        "Water evaporates, rises into clouds, cools, and falls back as rain over forests and rivers. "
    ) * 20
    tk = Tokenizer(models.BPE(unk_token="<unk>"))
    tk.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    trainer = trainers.BpeTrainer(vocab_size=256, special_tokens=["<unk>", "<s>", "</s>"])
    tk.train_from_iterator([sample], trainer=trainer)
    tk.save(str(tk_path))

    ids = tk.encode(sample).ids
    assert len(ids) >= 256
    arr = np.asarray(ids[:512] if len(ids) >= 512 else (ids * 4)[:512], dtype=np.uint32)
    arr.tofile(corpus_dir / "shard_a.u32")
    arr.tofile(corpus_dir / "shard_b.u32")
    (corpus_dir / "_holdout.json").write_text(json.dumps({"shard_a": 64, "shard_b": 64}), encoding="utf-8")
    return corpus_dir, tk_path


def _run(script: str, env: dict) -> subprocess.CompletedProcess:
    full_env = {**os.environ, **env}
    proc = subprocess.run(
        [sys.executable, "-u", script],
        cwd=ROOT,
        env=full_env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, f"{script} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    return proc


@pytest.mark.parametrize(
    "arm,extra_env",
    [
        ("off", {}),
        ("gqa_anchor", {"CB_KV_HEADS": "2", "CB_ANCHOR_EVERY": "2", "CB_ANCHOR_WINDOW": "32",
                        "CB_CONV": "4", "CB_OUT_GATE": "silu"}),
        ("v2_tied", {"CB_KV_HEADS": "2", "CB_ANCHOR_EVERY": "2", "CB_ANCHOR_WINDOW": "32",
                     "CB_CONV": "4", "CB_OUT_GATE": "silu", "CB_TIE_EMBED": "1", "CB_FFN_MULT": "3"}),
    ],
)
def test_train_colab_resume_and_needle_smoke(tmp_path: pathlib.Path, arm: str, extra_env: dict):
    corpus_dir, tk_path = _make_tiny_corpus(tmp_path)
    ckpt = tmp_path / f"{arm}.pt"
    needle_out = tmp_path / f"needle_{arm}.json"

    base_env = {
        "CB_DEVICE": "cpu",
        "CB_BACKBONE": "hybrid",
        "CB_D": "32",
        "CB_L": "4",
        "CB_HEADS": "4",
        "CB_ATTN_EVERY": "2",
        "CB_WINDOW": "8",
        "CB_B": "2",
        "CB_S": "16",
        "CB_LR": "1e-3",
        "CB_WARMUP": "1",
        "CB_EVAL": "2",
        "CB_HEALTH": "0",
        "CB_GEN": "0",
        "CB_CKPT": str(ckpt),
        "CB_CKPT_EVERY": "2",
        "CB_HELD": "1",
        "CB_HELD_EVERY": "2",
        "CB_CORPUS": str(corpus_dir),
        "CUBBY_SPM": str(tk_path),
        "CB_AMP": "0",
        "CB_MINGRU_TRITON": "0",
        "CB_HIGHWAY": "off",
        **extra_env,
    }

    # Fresh run to step 2
    _run("validation/train_colab.py", {**base_env, "CB_STEPS": "2"})
    assert ckpt.exists()
    assert pathlib.Path(str(ckpt) + ".held.json").exists()

    # Resume to step 4
    resumed = _run("validation/train_colab.py", {**base_env, "CB_STEPS": "4"})
    assert "resumed from" in resumed.stdout
    held = json.loads(pathlib.Path(str(ckpt) + ".held.json").read_text(encoding="utf-8"))
    assert held["evals"][-1]["step"] == 4
    if arm == "v2_tied":
        assert held["meta"].get("tie_embed") is True
        assert held["meta"].get("anchor_every") == 2

    # Needle probe at both inside-window (16) and beyond-local-window (32) lengths
    _run(
        "validation/exp_needle_recall.py",
        {
            "CB_CKPT": str(ckpt),
            "CB_CORPUS": str(corpus_dir),
            "CUBBY_SPM": str(tk_path),
            "CB_LENGTHS": "16,32",
            "CB_DEPTHS": "0.0,1.0",
            "CB_TRIALS": "2",
            "CB_DISTRACT": "3",
            "CB_OUT": str(needle_out),
        },
    )
    data = json.loads(needle_out.read_text(encoding="utf-8"))
    trained = data["tables"]["TRAINED MODEL"]
    assert "16" in trained and "32" in trained
    for ln in ("16", "32"):
        for v in trained[ln].values():
            assert isinstance(v, (int, float)) and v == v
