"""The kit's flex phase (``validation/pod/kit_0144_flex.py``) and its check (``flex_check_0144.py``), order 0144 at
0161's ruling 11 (Cowork 2026-12-31 06:26): flex against the reference on the box's card, before pair, recorded, never
a stop. On the CPU: the phase skips a session with no flex shape, records the check's numbers, and records a failed
check without stopping; the check counts flex's calls in each pass and catches every attention layer, and goes down an
S when the reference does not fit. The values themselves are the box's (a GPU and torch's flex_attention)."""
from __future__ import annotations

import json
import os
import pathlib
import sys
import types
import warnings

import pytest

POD = pathlib.Path(__file__).resolve().parents[2] / "validation" / "pod"
sys.path.insert(0, str(POD))

torch = pytest.importorskip("torch")
import flex_check_0144 as FC  # noqa: E402
import kit_0144_flex as KX  # noqa: E402
from pod_remote import FolderRemote  # noqa: E402

PLAN = {"base": {"CB_NO_FLEX": "1", "CB_S": "2048"}, "fixed": {"CB_SEED": "0"},
        "rate": {"shapes": {"approved": {"CB_D": "1536"}, "approved_flex": {"CB_D": "1536", "CB_NO_FLEX": "0"}}}}


def ctx_of(tmp_path, rate):
    work = tmp_path / "kit"
    for d in ("logs", "runs"):
        (work / d).mkdir(parents=True, exist_ok=True)
    (tmp_path / "remote").mkdir(exist_ok=True)
    return types.SimpleNamespace(plan=PLAN, state={"rate": rate, "done": ["rate"]}, work=str(work),
                                 logs=str(work / "logs"), runs=str(work / "runs"),
                                 remote=FolderRemote(str(tmp_path / "remote")), manifest={"named": {}},
                                 path=lambda k: f"/in/{k}", run_dir=lambda n: str(work / "runs" / n))


def test_a_session_with_no_flex_shape_that_benched_skips_the_check(tmp_path, monkeypatch):
    ran = []
    monkeypatch.setattr(KX.P, "run", lambda *a, **k: ran.append(a) or 0)
    ctx = ctx_of(tmp_path, {"approved": {"fits": False}, "approved_flex": {"failed": "no flex"}})
    assert KX.flex(ctx) is None and ran == [] and "no flex shape" in ctx.state["flex"]["skipped"]


def test_the_check_runs_at_the_first_shape_and_its_numbers_go_in_the_state_and_up(tmp_path, monkeypatch):
    seen = {}

    def run(ctx, cmd, env, log, check=True):
        seen.update(cmd=cmd, env=env)
        out = cmd[cmd.index("--out") + 1]
        json.dump({"S": 2048, "flex_calls": 10, "reference_flex_calls": 0, "attn_max_abs": 0.0039, "attn_rel": 0.002,
                   "loss_flex": 11.9, "loss_reference": 11.9, "loss_diff": 1e-4, "finite": True, "did_not_fit": []},
                  open(out, "w", encoding="utf-8"))
        return 0

    monkeypatch.setattr(KX.P, "run", run)
    ctx = ctx_of(tmp_path, {"approved": {"fits": False}, "approved_flex": {"micro": 4}, "card": "NVIDIA L40S"})
    assert KX.flex(ctx) is None
    assert seen["cmd"][2] == KX.SCRIPT and seen["env"]["CB_D"] == "1536" and "CB_NO_FLEX" not in seen["env"]
    f = ctx.state["flex"]
    assert f["shape"] == "approved" and f["S"] == 2048 and f["flex_calls"] == 10 and f["reference_flex_calls"] == 0
    up = json.loads((tmp_path / "remote" / "runs" / "flex.json").read_text(encoding="utf-8"))
    assert up["flex_shape"] == "approved_flex" and up["card"] == "NVIDIA L40S" and up["exit"] == 0


def test_a_check_that_fails_is_recorded_and_the_session_goes_on(tmp_path, monkeypatch):
    monkeypatch.setattr(KX.P, "run", lambda *a, **k: 1)
    ctx = ctx_of(tmp_path, {"approved_flex": {"micro": 4}})
    assert KX.flex(ctx) is None                                   # never False: pair still runs
    assert ctx.state["flex"]["exit"] == 1 and "exited 1" in ctx.state["flex"]["failed"]


class Mixer(torch.nn.Module):
    def __init__(self, hb):
        super().__init__()
        self.hb, self.lin = hb, torch.nn.Linear(4, 4)

    def forward(self, x):
        y = self.lin(x)
        return self.hb.flex_attention(y) if os.environ.get("CB_NO_FLEX") == "0" else y * 1.0


class Tiny:
    def __init__(self, hb):
        self.backbone = torch.nn.Sequential(Mixer(hb), Mixer(hb))
        self.emb = torch.nn.Embedding(8, 4)

    def forward(self, tokens):
        return self.backbone(self.emb(tokens)) @ self.emb.weight.T


def test_one_pass_counts_flex_and_catches_every_attention_layer(monkeypatch):
    hb = types.SimpleNamespace(flex_attention=lambda y: y + 1e-3)
    m = Tiny(hb)
    mixers = [(n, mod) for n, mod in m.backbone.named_modules() if isinstance(mod, Mixer)]
    tokens = torch.randint(0, 8, (1, 6))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                         # autocast("cuda") on a CPU build: off, and says so
        lf, loss_f, of, nf = FC.one_pass(torch, m, tokens, True, hb, mixers)
        lr, loss_r, orf, nr = FC.one_pass(torch, m, tokens, False, hb, mixers)
    assert nf == 2 and nr == 0 and set(of) == set(orf) == {"0", "1"}
    d = FC._diff(of["1"], orf["1"])
    assert 0 < d["max_abs"] < 0.01 and d["rel"] is not None and loss_f != loss_r
    assert hb.flex_attention(torch.zeros(1)).item() == pytest.approx(1e-3)        # the counter is taken off


def test_the_check_goes_down_an_S_when_the_reference_does_not_fit_and_says_which(tmp_path, monkeypatch):
    def check(S, seed=0):
        if S == 2048:
            raise torch.cuda.OutOfMemoryError("CUDA out of memory. Tried to allocate 3 GiB")
        return {"S": S, "flex_calls": 10, "reference_flex_calls": 0, "attn_max_abs": 0.0, "attn_rel": 0.0,
                "loss_flex": 1.0, "loss_reference": 1.0, "loss_diff": 0.0, "finite": True}

    monkeypatch.setattr(FC, "check", check)
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    out = tmp_path / "flex.json"
    assert FC.main(["--out", str(out)]) == 0
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert rec["S"] == 1024 and [r["S"] for r in rec["did_not_fit"]] == [2048] and "out of memory" in rec["did_not_fit"][0]["oom"]


# --- trunk_step (Cowork 2026-12-31 07:14): the gradients through flex, then the trunk's own step, after pair ---

def test_grad_pass_counts_flex_and_the_groups_name_each_layer(monkeypatch):
    hb = types.SimpleNamespace(flex_attention=lambda y: y * 1.001)
    m = Tiny(hb)
    named = [(f"embedding.{n}", q) for n, q in m.emb.named_parameters()] + list(m.backbone.named_parameters())
    tokens = torch.randint(0, 8, (1, 6))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lf, gf, nf = FC.grad_pass(torch, m, named, tokens, True, hb)
        lr, gr, nr = FC.grad_pass(torch, m, named, tokens, False, hb)
    assert nf == 2 and nr == 0 and set(gf) == set(gr) == {n for n, _q in named}
    assert all(q.grad is None for _n, q in named)                       # nothing left on the parameters
    assert any((gf[n] - gr[n]).abs().max() > 0 for n in gr) and lf != lr
    assert {FC._group(n) for n in gr} == {"embedding", "0", "1"}
    assert FC._group("layers.12.mix.qkv.weight") == "layers.12" and FC._group("norm.weight") == "norm"


def test_the_grad_check_falls_back_an_S_the_same_way(tmp_path, monkeypatch):
    def grad_check(S, seed=0):
        if S == 2048:
            raise torch.cuda.OutOfMemoryError("CUDA out of memory.")
        return {k: 0 for k in FC.SHOWN[True]} | {"S": S}

    monkeypatch.setattr(FC, "grad_check", grad_check)
    monkeypatch.setattr(FC, "check", lambda S, seed=0: pytest.fail("the forward check ran"))
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    out = tmp_path / "g.json"
    assert FC.main(["--out", str(out), "--grad"]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["S"] == 1024


def _step_ctx(tmp_path, left_h):
    ctx = ctx_of(tmp_path, {"approved": {"fits": False}, "approved_flex": {"micro": 4}})
    ctx.plan = dict(PLAN, fixed={"CB_SEED": "0", "CB_TOKENS_PER_STEP": "131072", "CB_S": "2048"})
    ctx.clock = types.SimpleNamespace(left_h=lambda: left_h)
    return ctx


def _fake_run(seen):
    def run(ctx, cmd, env, log, check=True):
        seen.append((cmd, env, log))
        if "--grad" in cmd:
            json.dump({"S": 2048, "flex_calls": 7, "reference_flex_calls": 0, "grad_worst_layer": "layers.3",
                       "grad_worst_rel": 0.004, "gnorm_flex": 2.0, "gnorm_reference": 2.001, "finite": True},
                      open(cmd[cmd.index("--out") + 1], "w", encoding="utf-8"))
        else:
            d = env["CB_DRIVE_DIR"]
            os.makedirs(d, exist_ok=True)
            rows = [{"event": "steps_total", "steps": 40}]
            rows += [{"step": s, "loss": 11 - s / 10, "tok_s": 9000 if s == 5 else 14500 + s, "mfu": 0.25} for s in range(5, 45, 5)]
            rows += [{"step": 20, "val": {"_mix": 9.0}, "val_s": 41.5}, {"event": "ckpt", "step": 18, "save_s": 12.3},
                     {"step": 40, "val": {"_mix": 8.0}, "val_s": 40.9}]
            open(os.path.join(d, "k0144_trunk_step_metrics.jsonl"), "w", encoding="utf-8").write(
                "".join(json.dumps(r) + "\n" for r in rows))
        return 0
    return run


def test_trunk_step_runs_the_gradients_then_the_step_and_records_their_seconds(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(KX.P, "run", _fake_run(seen))
    ctx = _step_ctx(tmp_path, 1.2)
    assert KX.trunk_step(ctx) is None
    (gcmd, genv, _), (scmd, senv, slog) = seen
    assert "--grad" in gcmd and "CB_NO_FLEX" not in genv and genv["CB_D"] == "1536"
    assert scmd[-1] == "validation/train_base.py" and senv["CB_NO_FLEX"] == "0" and senv["CB_MICRO"] == "4"
    assert senv["CB_STEPS"] == "40" and senv["CB_EVAL"] == "20" and senv["CB_GEN"] == "0" and slog == "train_trunk_step.log"
    r = ctx.state["trunk_step"]
    assert r["grad"]["grad_worst_layer"] == "layers.3" and r["grad"]["flex_calls"] == 7
    st = r["step"]
    assert st["accumulation"] == 16 and st["val_s"] == [41.5, 40.9] and st["ckpt_save_s"] == [12.3]
    assert st["tok_s"][0] == 9000 and st["tok_s_after_first"] == 14525 and st["steps"] == 40 and st["exit"] == 0
    assert (tmp_path / "remote" / "runs" / "flex_grad.json").exists()


def test_trunk_step_with_too_little_clock_runs_the_gradients_alone(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(KX.P, "run", _fake_run(seen))
    ctx = _step_ctx(tmp_path, 0.2)
    KX.trunk_step(ctx)
    assert len(seen) == 1 and "--grad" in seen[0][0]
    assert "the gradient check alone" in ctx.state["trunk_step"]["step"]["skipped"]


def test_trunk_step_skips_a_session_with_no_flex_shape(tmp_path, monkeypatch):
    monkeypatch.setattr(KX.P, "run", lambda *a, **k: pytest.fail("ran"))
    ctx = ctx_of(tmp_path, {"approved": {"fits": False}})
    KX.trunk_step(ctx)
    assert "no flex shape" in ctx.state["trunk_step"]["skipped"]
