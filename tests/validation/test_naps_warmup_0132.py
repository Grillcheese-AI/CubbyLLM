"""Order 0132 step 1b's read (`validation/naps_warmup_0132.py read`): the line on the on boots' first stops, the control
on the off boots' (void below 3 of 5 slow), and the kill on a differing verdict or anything the warm-up left behind."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import naps_warmup_0132 as W  # noqa: E402


def boot(i, stop, verdict="refused", rng=(1, 0), files=()):
    arm = W.ARMS[i % 2]
    return {"i": i, "arm": arm, "boot_s": 60.0, "warmup": {"s": 0.5} if arm == "on" else None, "mounted_napper": True,
            "rng_after_boot": list(rng), "files_after_boot": list(files),
            "first": {"t_s": 0.02, "verdict": verdict, "cert": "a", "nap": {"busy": True, "ended": "stopped", "stop_s": stop}},
            "turns": [{"id": f"q{k}", "t_s": 1.0, "verdict": "refused", "cert": "b"} for k in range(5)]}


def read(tmp_path, monkeypatch, rows):
    monkeypatch.setattr(W, "OUT", tmp_path)
    (tmp_path / "boots.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return W.read(str(tmp_path / "out.json"))


def test_fast_on_boots_and_slow_off_boots_meet_the_line(tmp_path, monkeypatch):
    res = read(tmp_path, monkeypatch, [boot(i, 4.4 if i % 2 == 0 else 0.05) for i in range(10)])
    assert res["boots"] == {"off": 5, "on": 5} and res["arms"]["off"]["slower_than_line"] == 5
    assert res["line"] and not res["kill"] and not res["void"]


def test_off_boots_that_stop_fast_void_the_read(tmp_path, monkeypatch):
    res = read(tmp_path, monkeypatch, [boot(i, 4.4 if i in (0, 2) else 0.05) for i in range(10)])
    assert res["void"] and not res["line"] and not res["kill"]


def test_one_slow_on_boot_misses_the_line(tmp_path, monkeypatch):
    res = read(tmp_path, monkeypatch, [boot(i, 4.4 if i % 2 == 0 or i == 9 else 0.05) for i in range(10)])
    assert not res["line"] and not res["kill"] and res["arms"]["on"]["slower_than_line"] == 1


def test_a_differing_verdict_or_a_moved_stream_is_the_kill(tmp_path, monkeypatch):
    rows = [boot(i, 4.4 if i % 2 == 0 else 0.05) for i in range(10)]
    rows[3]["first"]["verdict"] = "right"
    assert read(tmp_path, monkeypatch, rows)["kill"]
    rows = [boot(i, 4.4 if i % 2 == 0 else 0.05, rng=(1, 0) if i % 2 == 0 else (1, 128)) for i in range(10)]
    res = read(tmp_path, monkeypatch, rows)
    assert res["kill"] and res["left_behind"] and not res["line"]
    rows = [boot(i, 4.4 if i % 2 == 0 else 0.05, files=() if i % 2 == 0 else ("x.jsonl",)) for i in range(10)]
    assert read(tmp_path, monkeypatch, rows)["kill"]
