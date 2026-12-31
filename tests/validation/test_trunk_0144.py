"""The kit's ``trunk`` phase (``validation/pod/kit_0144_trunk.py``; order 0144, Cowork 2026-12-31 07:30, 0161's
ruling 12) on the CPU:

- flex's gradients are held at Cowork's bar (every layer at or under 5% of its largest reference gradient, the norms
  within 1%, flex called in its pass and never in the reference's), and a trunk with any of them short does not start;
- the leg's shares become train_base's sources file;
- a slot of the trunk uploaded as it lands is fetched back whole by a new box, and the trainer there resumes from
  it to its final (the box lost at a slot, then a new one, as Cowork asked before the trunk's line);
- the home side's manifest lists every file of the leg with its bytes and sha256, from the cache or the shards.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import threading
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POD = ROOT / "validation" / "pod"
sys.path.insert(0, str(POD))

import kit_0144 as KIT_M  # noqa: E402
import kit_0144_trunk as KR  # noqa: E402
import pod_phases as P  # noqa: E402
import trunk_inputs_0144 as TI  # noqa: E402
from pod_remote import sha256  # noqa: E402

BAR = {"layer_rel": 0.05, "gnorm_rel": 0.01}
HELD = {"exit": 0, "finite": True, "flex_calls": 7, "reference_flex_calls": 0, "grad_worst_layer": "layers.3",
        "grad_worst_rel": 0.031, "gnorm_rel_diff": 0.004}


@pytest.mark.parametrize("change, said", [
    ({}, None),
    ({"grad_worst_rel": 0.0501}, "the worst layer (layers.3) differs by 0.0501"),
    ({"gnorm_rel_diff": 0.0101}, "the gradient norms differ by 0.0101"),
    ({"reference_flex_calls": 1}, "in the reference's"),
    ({"flex_calls": 0}, "flex calls 0"),
    ({"finite": False}, "did not run whole"),
    ({"exit": 1}, "did not run whole"),
    ({"grad_worst_rel": None}, "differs by None"),
])
def test_flex_is_held_only_at_cowork_bar(change, said):
    why = KR.flex_held(dict(HELD, **change), BAR)
    assert why is None if said is None else said in why, why
    assert KR.flex_held({}, BAR) and "did not run whole" in KR.flex_held({}, BAR)


def test_the_committed_trunk_runs_the_approved_shape_with_flex_to_the_full_runs_steps_at_the_bar():
    cfg = json.loads((POD / "trunk_0144.json").read_text(encoding="utf-8"))
    assert cfg["shape"] == "approved_flex" and cfg["env"]["CB_NO_FLEX"] == "0" and cfg["flex_bar"] == BAR
    assert cfg["steps"] == 114822 and cfg["leg"] == "leg_1"         # 15.05B at 131,072 a step: Monday's slot is mid-run
    leg = json.loads((ROOT / "validation" / "builders" / "mix_0144.json").read_text(encoding="utf-8"))["leg_1"]
    names = {s["name"] for s in leg["sources"]}
    assert abs(sum(s["share"] for s in leg["sources"]) - 1) < 1e-4 and "emdat" not in names
    assert not names & {"facts", "creative", "commonsense", "conversation_new", "schema_plan", "request_reading", "route"}


def smoke_ctx(work, remote):
    a = KIT_M.args(["--smoke", "--work", str(work), "--remote", f"folder:{remote}", "--ceiling", "3"])
    return KIT_M.start(a)


def trunk_corpus(remote):
    """The leg's two shards (the smoke's learnable cycle) under inputs/trunk_c3/, with the box's manifest."""
    import numpy as np
    d = remote / "inputs" / "trunk_c3"
    d.mkdir(parents=True)
    files = {}
    for name in ("books", "wikipedia"):
        ids = np.tile(np.arange(1, 13, dtype=np.uint32), 2000)
        ids.tofile(d / f"{name}.u32")
    json.dump({"books": 24000 - 400, "wikipedia": 24000 - 400}, open(d / "_sizes.json", "w"))
    json.dump({"books": 400, "wikipedia": 400}, open(d / "_holdout.json", "w"))
    for f in sorted(os.listdir(d)):
        files[f] = {"bytes": os.path.getsize(d / f), "sha256": sha256(str(d / f))}
    json.dump({"leg": "leg_1", "corpus": "trunk_c3", "files": files}, open(d / "trunk_inputs.json", "w"))


def configure(monkeypatch, tmp_path):
    cfg = {"shape": "approved", "leg": "leg_1", "corpus": "trunk_c3", "steps": 40, "flex_bar": BAR,
           "env": {"CB_NO_FLEX": "1", "CB_WARMUP": "2", "CB_CKPT_MIN": "0", "CB_EVAL": "100000000", "CB_STABLE_END": "0",
                   "CB_GEN": "0"}}
    (tmp_path / "trunk.json").write_text(json.dumps(cfg), encoding="utf-8")
    mix = {"leg_1": {"sources": [{"name": "books", "share": 0.6}, {"name": "wikipedia", "share": 0.4}]}}
    (tmp_path / "mix.json").write_text(json.dumps(mix), encoding="utf-8")
    monkeypatch.setattr(KR, "CONFIG", str(tmp_path / "trunk.json"))
    monkeypatch.setattr(KR, "MIX", str(tmp_path / "mix.json"))
    monkeypatch.setattr(KIT_M.DB, "start", lambda ctx: None)    # the page is not this test's (two boxes, one port)


def test_a_trunk_short_of_the_bar_or_the_clock_does_not_start_and_says_why(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    ctx = smoke_ctx(tmp_path / "w", tmp_path / "remote")
    ctx.state["rate"] = {"approved": {"micro": 2}}
    ctx.state["trunk_step"] = {"grad": dict(HELD, grad_worst_rel=0.2)}
    assert KR.trunk(ctx) is None and "differs by 0.2" in ctx.state["trunk"]["skipped"]
    ctx.state["trunk_step"] = {"grad": HELD}
    ctx.state["rate"] = {"approved": {"fits": False}}
    assert KR.trunk(ctx) is None and "no benched approved" in ctx.state["trunk"]["skipped"]
    assert not (tmp_path / "w" / "runs" / "trunk").exists() or not list((tmp_path / "w" / "runs" / "trunk").glob("*.pt"))


@pytest.mark.skipif(os.environ.get("CB_POD_TESTS") == "0", reason="CB_POD_TESTS=0")
def test_a_slot_uploaded_as_it_lands_is_fetched_back_whole_by_a_new_box_which_resumes_from_it(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    remote = tmp_path / "remote"
    ctx = smoke_ctx(tmp_path / "box1", remote)
    trunk_corpus(remote)
    ctx.state["rate"] = {"approved": {"micro": 2}}
    ctx.state["trunk_step"] = {"grad": HELD}
    monkeypatch.setattr(KR, "RETRIES", 1)                       # box 1 is lost at its slot: no second run there

    def lose_the_box():                                         # SIGKILL the trainer once a slot >= 2 is on the remote
        for _ in range(2400):
            up = (ctx.state.get("last_step_uploaded") or {}).get("trunk") or {}
            child = getattr(ctx, "child", None)
            if up.get("step", -1) >= 2 and child is not None and child.poll() is None:
                child.kill()
                return
            time.sleep(0.25)

    t = threading.Thread(target=lose_the_box, daemon=True)
    t.start()
    assert KR.trunk(ctx) is False
    t.join(timeout=5)
    up = ctx.state["last_step_uploaded"]["trunk"]
    slot = next(f for f in up["files"] if f.endswith(".pt"))
    first = sha256(str(tmp_path / "box1" / "runs" / "trunk" / os.path.basename(slot)))
    assert sha256(str(remote / slot)) == first                  # uploaded whole
    src = json.loads((tmp_path / "box1" / "runs" / "trunk" / "trunk_sources.json").read_text(encoding="utf-8"))
    assert src["sources"] == [{"name": "books", "weight": 0.6}, {"name": "wikipedia", "weight": 0.4}]

    ctx2 = smoke_ctx(tmp_path / "box2", remote)                 # a new box: the state from the remote
    assert ctx2.state["arm"] == "trunk" and ctx2.state["last_step_uploaded"]["trunk"]["step"] == up["step"]
    P.fetch_inputs(ctx2)
    got = tmp_path / "box2" / "runs" / "trunk" / os.path.basename(slot)
    assert sha256(str(got)) == first                            # fetched back whole
    side = json.loads((str(got) + ".json") and open(str(got) + ".json", encoding="utf-8").read())
    assert side["step"] == up["step"] and side["bytes"] == os.path.getsize(got)
    assert KR.trunk(ctx2) is True
    log = (tmp_path / "box2" / "logs" / "train_trunk.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"resumed .* @ step (\d+)", log)
    assert m and int(m.group(1)) == up["step"], log[-2000:]
    assert (remote / "runs" / "trunk" / "k0144_trunk_final.pt").exists()


def test_the_home_manifest_lists_every_file_of_the_leg_from_the_cache_or_the_shards(tmp_path, monkeypatch):
    cache, shards, out = tmp_path / "c3", tmp_path / "s191", tmp_path / "out"
    cache.mkdir()
    shards.mkdir()
    (cache / "books.u32").write_bytes(b"\x01\x00\x00\x00" * 100)
    (cache / "math.u32").write_bytes(b"\x02\x00\x00\x00" * 10)
    json.dump({"books": 10, "math": 1}, open(cache / "_holdout.json", "w"))
    json.dump({"books": 90, "math": 9}, open(cache / "_sizes.json", "w"))
    (shards / "dolly15k.u32").write_bytes(b"\x03\x00\x00\x00" * 50)
    json.dump({"train_tokens": 45, "held_out_tokens": 5}, open(shards / "dolly15k_meta.json", "w"))
    mix = {"leg_1": {"sources": [{"name": "books", "share": 0.9}, {"name": "dolly15k", "share": 0.1},
                                 {"name": "math", "share": 0.0}]}}
    (tmp_path / "mix.json").write_text(json.dumps(mix), encoding="utf-8")
    monkeypatch.setattr(TI, "MIX", str(tmp_path / "mix.json"))
    man = TI.build(str(cache), str(shards), str(out))
    assert set(man["files"]) == {"books.u32", "dolly15k.u32", "_holdout.json", "_sizes.json", "trunk_inputs.json"} - {"trunk_inputs.json"}
    assert man["files"]["dolly15k.u32"]["sha256"] == sha256(str(shards / "dolly15k.u32"))
    assert json.load(open(out / "_holdout.json")) == {"books": 10, "dolly15k": 5}
    assert json.load(open(out / "_sizes.json")) == {"books": 90, "dolly15k": 45}
    assert "from" not in json.dumps(json.load(open(out / "trunk_inputs.json")))      # no local path goes up
    mix["leg_1"]["sources"].append({"name": "nowhere", "share": 0.01})
    (tmp_path / "mix.json").write_text(json.dumps(mix), encoding="utf-8")
    with pytest.raises(SystemExit, match="nowhere"):
        TI.plan(str(cache), str(shards))


def test_a_corpus_folder_holding_a_shard_the_sources_do_not_name_or_missing_one_refuses_the_trunk(tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path)
    remote = tmp_path / "remote"
    ctx = smoke_ctx(tmp_path / "w", remote)
    trunk_corpus(remote)
    d = remote / "inputs" / "trunk_c3"
    (d / "emdat.u32").write_bytes(b"\x01\x00\x00\x00" * 8)
    man = json.loads((d / "trunk_inputs.json").read_text(encoding="utf-8"))
    man["files"]["emdat.u32"] = {"bytes": 32, "sha256": sha256(str(d / "emdat.u32"))}
    (d / "trunk_inputs.json").write_text(json.dumps(man), encoding="utf-8")
    ctx.state["rate"] = {"approved": {"micro": 2}}
    ctx.state["trunk_step"] = {"grad": HELD}
    assert KR.trunk(ctx) is None and "emdat (not in the sources)" in ctx.state["trunk"]["skipped"]
    assert KR.stray_shards(str(d), {"sources": [{"name": "books"}, {"name": "wikipedia"}, {"name": "emdat"},
                                                {"name": "chat"}]}) == ["chat (missing)"]


def test_the_upload_reads_each_file_once_hashing_what_it_sends_retries_a_failed_read_and_a_rerun_skips_what_is_up(tmp_path, monkeypatch):
    import hashlib
    import io
    cache, shards, out = tmp_path / "c3", tmp_path / "s191", tmp_path / "out"
    cache.mkdir()
    shards.mkdir()
    (cache / "books.u32").write_bytes(b"\x01\x00\x00\x00" * 100)
    json.dump({"books": 10}, open(cache / "_holdout.json", "w"))
    json.dump({"books": 90}, open(cache / "_sizes.json", "w"))
    (tmp_path / "mix.json").write_text(json.dumps({"leg_1": {"sources": [{"name": "books", "share": 1.0}]}}), encoding="utf-8")
    monkeypatch.setattr(TI, "MIX", str(tmp_path / "mix.json"))
    sent, calls = {}, []

    class Proc:
        def __init__(self, cmd, stdin=None):
            calls.append(cmd)
            self.cmd, self.stdin, self.returncode = cmd, io.BytesIO(), None
            self.stdin.close = lambda: sent.__setitem__(cmd[4], self.stdin.getvalue())

        def wait(self):
            self.returncode = 0
            return 0

        def kill(self):
            pass
    sha = TI.stream_put(str(cache / "books.u32"), "s3://b/p/inputs/trunk_c3/books.u32", "aws", "prof", popen=Proc,
                        block=48)                       # 400 bytes in 48-byte reopens: the same bytes, in order
    assert sha == hashlib.sha256(sent["s3://b/p/inputs/trunk_c3/books.u32"]).hexdigest() == sha256(str(cache / "books.u32"))
    assert calls[0][:4] == ["aws", "s3", "cp", "-"] and calls[0][-2:] == ["--profile", "prof"]
    tries = []

    def put(path, name):
        tries.append(name)
        if len(tries) == 1:
            raise OSError("No space left on device")
        return "f" * 64
    monkeypatch.setattr(TI.time, "sleep", lambda s: None)
    man = TI.build(str(cache), str(shards), str(out), put=put)
    assert tries == ["books.u32", "books.u32"] and man["files"]["books.u32"]["sha256"] == "f" * 64   # tried again
    prog = json.load(open(out / "_progress.local.json"))
    assert prog["books.u32"] == {"bytes": 400, "sha256": "f" * 64}
    TI.build(str(cache), str(shards), str(out), put=put)
    assert len(tries) == 2                                      # a rerun skips what is up

    def broken(path, name):
        raise OSError("No space left on device")
    (out / "_progress.local.json").unlink()
    with pytest.raises(OSError):
        TI.build(str(cache), str(shards), str(out), put=broken)    # five tries, then it says so


def test_the_upload_waits_while_the_guarded_disk_is_low_and_says_so_if_it_stays_low(monkeypatch):
    free, waits = iter([1e9, 2e9, 4e9]), []
    monkeypatch.setitem(TI.GUARD, "path", "C:/")
    TI.room(sleep=waits.append, free=lambda: next(free))
    assert waits == [10, 10]
    with pytest.raises(OSError, match="stayed under"):
        TI.room(sleep=lambda s: None, free=lambda: 1e9)
    monkeypatch.setitem(TI.GUARD, "path", None)
    TI.room(free=lambda: 0)                               # no guard: no wait
