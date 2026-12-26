"""Order 0095's read: the scoring (no generation; the keyed sentence strictly highest) and the report's numbers."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "validation"))

import exp_0095_b2 as E  # noqa: E402
import exp_0095_stats as S  # noqa: E402


def test_a_sentence_s_score_is_its_tokens_log_probs_after_the_separator_summed():
    vocab = {}
    encode = lambda s: [vocab.setdefault(w, len(vocab) + 2) for w in s.split()]   # noqa: E731
    seen = []
    encode("a b c")                           # the ids fixed before score() reads the sentences in its own order

    def logprobs(x, y):                       # log p = -token id / 10, so a sentence's sum is known
        seen.append(x.copy())
        return -y.astype(np.float64) / 10

    got = E.score(logprobs, encode, ["a b", "a b c", "a b", "c"], sep=1, batch=8)
    a, b, c = vocab["a"], vocab["b"], vocab["c"]                           # 2, 3, 4
    assert got["a b"] == (-(a + b) / 10, 2) and got["a b c"] == (-(a + b + c) / 10, 3)
    assert all(row[0] == 1 for x in seen for row in x)                     # every sentence read after "</s>"
    assert E.judge({"sentences": ["a b", "a b c"]}, got) == {"right": True, "right_mean": True, "margin": 0.4}
    assert E.judge({"sentences": ["c", "a b"]}, got) == {"right": True, "right_mean": False, "margin": 0.1}
    assert E.judge({"sentences": ["a b c", "a b"]}, got)["right"] is False
    assert E.judge({"sentences": ["a b", "a b"]}, got)["right"] is False   # a tie is not right


def test_the_report_flags_weak_areas_and_draws_the_regression_line(tmp_path, monkeypatch):
    items = tmp_path / "items.jsonl"
    items.write_text("", encoding="utf-8")

    def rows(arm, n_right_four):
        out = [{"head": {"arm": arm}}]
        for i in range(10):
            out.append({"id": f"Unit 1/A/{i}", "section": "Unit 1", "area": "Grammar: tenses", "kind": "four",
                        "chance": 0.25, "right": i < n_right_four, "right_mean": True, "margin": 1})
            out.append({"id": f"Unit 2/A/{i}", "section": "Unit 2", "area": "Vocabulary: travel", "kind": "circle",
                        "chance": 0.5, "right": True, "right_mean": True, "margin": 1})
        (tmp_path / f"results_{arm}.jsonl").write_text("\n".join(json.dumps(r) for r in out), encoding="utf-8")

    rows("base", 5)
    rows("talk", 4)
    monkeypatch.setattr(E, "LOGS", tmp_path)
    rep = S.report(str(items), out=str(tmp_path / "rep.json"))
    base = rep["sets"]["b2"]["base"]
    assert base["overall"]["n"] == 20 and base["overall"]["acc"] == 0.75 and base["overall"]["chance"] == 0.375
    lo, hi = base["overall"]["ci95"]
    assert lo < 0.75 < hi
    assert [w["area"] for w in base["weak"]] == ["Grammar: tenses"]           # 50% < 60% on four options
    line = rep["sets"]["b2"]["regression_line"]
    assert line["floor"] == round(0.75 - (hi - lo) / 2, 4) and line["talk"] == 0.7 and line["talk_holds"]
    assert "same_sample" not in rep["sets"]["b2"]
    # lfm scored a sample (Unit 1 only): every arm is also read on lfm's ids alone
    lfm = [{"head": {"arm": "lfm"}}] + [{"id": f"Unit 1/A/{i}", "section": "Unit 1", "area": "Grammar: tenses",
                                         "kind": "four", "chance": 0.25, "right": True, "right_mean": True,
                                         "margin": 1} for i in range(10)]
    (tmp_path / "results_lfm.jsonl").write_text("\n".join(json.dumps(r) for r in lfm), encoding="utf-8")
    same = S.report(str(items), out=str(tmp_path / "rep.json"))["sets"]["b2"]["same_sample"]
    assert {a: (v["n"], v["acc"]) for a, v in same.items()} == {"base": (10, 0.5), "talk": (10, 0.4), "lfm": (10, 1.0)}


def test_the_trained_on_search_counts_exact_token_runs_across_chunks(tmp_path):
    import exp_0095_trained_on as T
    rng = np.random.default_rng(0)
    arr = rng.integers(10, 50, 5000).astype(np.uint32)
    run = [7, 8, 9, 7]
    for at in (100, 1022, 3000):                      # one straddles a chunk's end (chunk 1024)
        arr[at:at + 4] = run
    path = tmp_path / "s.u32"
    arr.tofile(path)
    assert T.scan(str(path), [run, [7, 8, 9, 6], [11]], chunk=1024) == [3, 0, int(np.count_nonzero(arr == 11))]


def test_parity_compares_two_arms_rows_item_by_item(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "LOGS", tmp_path)                 # BLiMP's rows sit under LOGS
    rows = {"grilly": [(1, True, 0.5), (2, False, -0.2), (3, True, 1.0)],
            "torch": [(1, True, 0.5004), (2, True, 0.1), (4, True, 2.0)]}
    for arm, rs in rows.items():
        with E.rows_path("blimp", None, arm).open("w", encoding="utf-8") as f:
            f.write(json.dumps({"head": {"arm": arm}}) + "\n")
            f.writelines(json.dumps({"id": i, "right": r, "margin": m}) + "\n" for i, r, m in rs)
    got = E.parity("blimp", None, ["grilly", "torch"])
    assert got["items"] == 2 and got["only_one"] == 2 and got["verdict_differs"] == 1
    assert got["max_margin_diff"] == 0.3 and got["right"] == {"grilly": 1, "torch": 2}


def test_another_trunk_needs_a_label_so_the_450ms_rows_keep_their_names(monkeypatch, capsys):
    import pytest
    for argv in (["--run", "--set", "blimp", "--export", "x"], ["--run", "--set", "blimp", "--arm", "ckpt"],
                 ["--run", "--set", "blimp", "--arm", "ckpt", "--label", "p"]):
        monkeypatch.setattr(sys, "argv", ["exp_0095_b2.py", *argv])
        with pytest.raises(SystemExit):
            E.main()


def test_the_torch_arm_reads_a_cubby_model(monkeypatch, tmp_path):
    """``load_ckpt`` on the trunk ``export_base.load_trunk`` returns (a CubbyModel, no ``eval``: it has no modes):
    log p of each next token, from the model's own forward."""
    import torch
    from tokenizers import Tokenizer, models
    import export_base
    from cubbyllm.model.build import build_model
    meta = {"ctx": 6, "slots": 3, "gen_basis": 3, "gen_rank": 2, "attn_every": 3, "anchor_every": 3,
            "highway": "off", "conv": 4, "out_gate": "silu", "ffn_mult": 3, "tie_embed": True, "mem_every": 0,
            "D": 16, "L": 7, "heads": 4, "kv_heads": 2, "window": 4, "anchor_window": 8, "vocab": 40,
            "vocab_real": 40}
    torch.manual_seed(0)
    m = build_model(meta, "cpu")
    monkeypatch.setattr(export_base, "load_trunk", lambda path: (m, None))
    Tokenizer(models.WordLevel({"</s>": 1, "[UNK]": 0}, unk_token="[UNK]")).save(str(tmp_path / "tk.json"))
    logprobs, _enc, sep, dev = E.load_ckpt("x.pt", str(tmp_path / "tk.json"), threads=1)
    x = np.array([[1, 5, 9, 3, 7]], np.int64)
    y = np.array([[5, 9, 3, 7, 2]], np.int64)
    with torch.no_grad():
        want = torch.log_softmax(m.forward(torch.from_numpy(x)).float(), -1)[0, np.arange(5), y[0]].double().numpy()
    assert sep == 1 and dev == "cpu (torch)"
    np.testing.assert_allclose(logprobs(x, y)[0], want, rtol=1e-6)
