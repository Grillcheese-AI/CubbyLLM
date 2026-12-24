"""Order 0144, guard 2a: does the tied arm still learn with its table scaled by 1/sqrt(d)? A few CPU steps on
real tokens for three arms: tied with the table put back at N(0, 1) (as built before guard 2a), tied as built
now (scaled), separate tables. Same windows, same seed, same optimizer
as the trainer (AdamW 0.9/0.95, wd 0.1 on matrices, linear warmup to 6e-4).

    python validation/tied_steps_0144.py <a .u32 shard> [steps] [out.json] [arms, comma-separated]

Wired: NOT_WIRED (a probe).
"""
import math, os, sys, json, time, pathlib
os.environ["CB_NO_GRILLY"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import torch
import torch.nn.functional as F
from first_loss_0144 import meta_for, VOCAB_REAL
from cubbyllm.model.build import build_model

__wiring__ = "NOT_WIRED"

torch.set_num_threads(6)
SHARD, S, B, STEPS, WARM, LR = sys.argv[1], 256, 4, int(sys.argv[2]) if len(sys.argv) > 2 else 40, 10, 6e-4
toks = np.memmap(SHARD, dtype=np.uint32, mode="r")
rng = np.random.default_rng(144)
offs = rng.integers(0, len(toks) - S - 2, size=(STEPS + 1, B))
held = rng.integers(0, len(toks) - S - 2, size=8)


def batch(o):
    a = np.stack([np.asarray(toks[i:i + S + 1], dtype=np.int64) for i in o])
    a = np.minimum(a, VOCAB_REAL - 1)
    t = torch.from_numpy(a)
    return t[:, :-1], t[:, 1:]


def run(arm):
    model = build_model(meta_for("pilot", arm != "untied"), torch.device("cpu"), seed=0)
    if arm == "tied_unscaled":                  # the table as built before guard 2a: N(0, 1) rows
        with torch.no_grad():
            model.embedding.core.weight.mul_(math.sqrt(model.embedding.core.weight.shape[1]))
    params = list({id(p): p for p in model.parameters()}.values())
    decay = [p for p in params if p.dim() >= 2]
    nod = [p for p in params if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": 0.1}, {"params": nod, "weight_decay": 0.0}],
                            lr=LR, betas=(0.9, 0.95), eps=1e-8)
    hx, hy = batch(held)

    def held_loss():
        with torch.no_grad():
            return float(F.cross_entropy(model.forward(hx).float().reshape(-1, model.head.vocab), hy.reshape(-1)))
    out = {"arm": arm, "held": [(0, round(held_loss(), 3))], "train": []}
    t0 = time.time()
    for step in range(1, STEPS + 1):
        for g in opt.param_groups:
            g["lr"] = LR * min(1.0, step / WARM)
        x, y = batch(offs[step])
        loss = F.cross_entropy(model.forward(x).float().reshape(-1, model.head.vocab), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        out["train"].append(round(float(loss), 3))
        if step % 10 == 0:
            out["held"].append((step, round(held_loss(), 3)))
    out["seconds"] = round(time.time() - t0, 1)
    print(json.dumps({"arm": arm, "held": out["held"], "train_first5": out["train"][:5],
                      "train_last5": out["train"][-5:], "s": out["seconds"]}), flush=True)
    return out


if __name__ == "__main__":
    arms = sys.argv[4].split(",") if len(sys.argv) > 4 else ["tied_unscaled", "tied", "untied"]
    res = [run(a) for a in arms]                    # under 8 GB and off the card (CB_NO_GRILLY): no lock needed
    pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else "validation/logs/tied_steps_0144.json").write_text(json.dumps(res))
