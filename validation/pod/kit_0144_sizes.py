"""kit_0144_sizes -- what the kit's checkpoints weigh on the box, from the plan (order 0144; Cowork 2026-12-25 21:52).

Each run's shape is built from the plan the way the trainer builds it (``train_base.arch_meta`` and ``build_model``,
on the meta device, so nothing is allocated) and its checkpoint list counted (``params_of``: the router is saved
beside it, frozen, and counted apart). A full save (a slot, ``latest``, ``stable_end``) is ``train_base.payload``:
the fp32 parameters and AdamW's two fp32 moments, three times the parameters' bytes; a run that freezes the trunk
(``CB_QFHRR_FREEZE``) keeps moments for its head alone, about the parameters' bytes. A final drops the optimizer.

Per run the disk keeps at most what the smoke leaves (``tests/validation/test_kit_0144.py``): ``latest`` in ``local/``,
slots a and b, ``stable_end`` twice when ``CB_STABLE_END`` is on, and the final twice (``local/`` and the run
folder); a run shorter than its ``CB_CKPT_MIN`` writes fewer slots. A save's ``.tmp`` adds one full save while it
is written. Nothing is deleted during a session. The
qFHRR heads (order 0146) are left out of the count (thousands of parameters against millions).

A slot is rewritten ``2 x CB_CKPT_MIN`` after it lands (two slots, alternating), so the watcher's upload of it has
that long; the rate it needs is the slot's bytes over that window.

  python validation/pod/kit_0144_sizes.py --out validation/logs/kit_sizes_0144_<date>.json

Wired: STANDALONE (a planning read; nothing imports it).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

__wiring__ = "STANDALONE"

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, "kit_0144_plan.json")
#: the box, from AWS's G7e page (https://aws.amazon.com/ec2/instance-types/g7e/, read 2026-12-25): g7e.2xlarge
BOX = {"instance": "g7e.2xlarge", "nvme_tb": 1.9, "network_gbps": 50, "memory_gib": 64,
       "source": "https://aws.amazon.com/ec2/instance-types/g7e/ (read 2026-12-25)"}
VOCAB = 127996


def count(env: dict) -> dict:
    """One shape's parameters, counted in a child process: the trainer reads its settings from the environment
    once, at import."""
    code = ("import json, sys, torch; sys.path.insert(0, 'validation'); import train_base as T\n"
            f"v = {VOCAB}; vp = -(-v // T.VOCAB_PAD) * T.VOCAB_PAD; meta = T.arch_meta(v, vp)\n"
            "dev = torch.device('meta')\n"
            "with dev: m = T.build_model(meta, dev)\n"
            "ps = T.params_of(m)\n"
            "print(json.dumps({'params': sum(p.numel() for p in ps), 'bytes': sum(p.numel() * p.element_size() for p in ps),"
            " 'router': sum(p.numel() for p in m.context_source.parameters()), 'tie_embed': bool(meta.get('tie_embed'))}))")
    repo = os.path.dirname(os.path.dirname(HERE))
    out = subprocess.run([sys.executable, "-c", code], cwd=repo, env={**os.environ, **env, "CB_VOCAB": str(VOCAB)},
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def runs(plan: dict) -> list[dict]:
    """Every run of the session that writes checkpoints, with its shape and what it saves."""
    base, fixed = plan["base"], plan["fixed"]
    first = next(iter(plan["rate"]["shapes"]))
    out = [{"name": f"resume_{first}", "env": {**base, **fixed, **plan["rate"]["shapes"][first]}, "stable_end": False,
            "ckpt_min": plan["rate"]["resume"]["ckpt_min"]}]
    for arm, shape in plan["pair"]["arms"].items():
        out.append({"name": arm, "env": {**base, **fixed, **shape}})
    for block in ("qfhrr_0146", "qfhrr_0146_b"):
        b = plan[block]
        for r in b["runs"]:
            if r.get("read_only"):
                continue
            env = {**base, **b["fixed"], **b["shape"], **r.get("shape", {})}
            out.append({"name": r["name"], "env": env, "frozen": r["env"].get("CB_QFHRR_FREEZE") == "1"})
    for r in out:
        r.setdefault("stable_end", r["env"].get("CB_STABLE_END", "1") == "1")
        r.setdefault("ckpt_min", float(r["env"].get("CB_CKPT_MIN", 45)))
        r.setdefault("frozen", False)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = json.load(open(PLAN, encoding="utf-8"))
    shapes, rows = {}, []
    for r in runs(plan):
        key = json.dumps({k: r["env"].get(k) for k in ("CB_D", "CB_L", "CB_HEADS", "CB_KV_HEADS", "CB_TIE_EMBED")})
        if key not in shapes:
            shapes[key] = {**json.loads(key), **count(r["env"])}
        s = shapes[key]
        final = s["bytes"] / 1e9
        full = final * (1 if r["frozen"] else 3)
        files = (3 + 2 * r["stable_end"]) * full + 2 * final
        window = 2 * r["ckpt_min"]
        rows.append({"run": r["name"], "params": s["params"], "frozen": r["frozen"], "slot_gb": round(full, 2),
                     "final_gb": round(final, 2), "on_disk_gb": round(files, 2), "slot_window_min": window,
                     "upload_mb_s_needed": round(full * 1e3 / (window * 60), 1)})
    total = sum(r["on_disk_gb"] for r in rows)
    peak = total + max(r["slot_gb"] for r in rows)
    doc = {"order": "0144", "what": "the kit's checkpoints on the box, from the plan (meta-device counts)",
           "plan": os.path.relpath(PLAN, os.path.dirname(os.path.dirname(HERE))).replace(os.sep, "/"),
           "box": BOX, "shapes": list(shapes.values()), "runs": rows,
           "session_on_disk_gb": round(total, 1), "session_peak_gb": round(peak, 1),
           "line_rate_s_for_largest_slot": round(max(r["slot_gb"] for r in rows) * 8 / BOX["network_gbps"], 1),
           "kit_disk_check": "pod_phases.fetch_inputs: free >= 1.2 x the inputs + 100 GiB (DISK_SPARE_GB)"}
    json.dump(doc, open(a.out, "w", encoding="utf-8"), indent=1)
    for r in rows:
        print(f"{r['run']:>16}: {r['params']:>13,} params, slot {r['slot_gb']:6.2f} GB, final {r['final_gb']:5.2f}, "
              f"on disk {r['on_disk_gb']:6.2f}, window {r['slot_window_min']:g} min -> {r['upload_mb_s_needed']} MB/s")
    print(f"session: {total:.1f} GB on disk, {peak:.1f} GB at peak; the box's NVMe {BOX['nvme_tb']} TB")


if __name__ == "__main__":
    main()
