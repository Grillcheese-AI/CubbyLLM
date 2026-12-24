"""Generate base_v2_0143.ipynb: order 0143 -- Base-v2 backbone bake-off on ``token_cache_base``.

Three matched arms x seeds 0 and 1 (30,000 steps = 0.98B tokens, d=512, L=8, B=32, S=1024):
  - ``off``: H-D4 / 0107 reference (8-head MHA, window 512, MinGRU v1, untied head)
  - ``gqa_anchor``: GQA (8Q/2KV) + anchor layer (every 3rd attn layer, window 2048) + 0108 Arm-3 MinGRU v2
  - ``v2_tied``: ``gqa_anchor`` + tied input/output embeddings + ``ffn_mult=3``

Then the needle probe at 256, 512, 1,024, and 2,048 tokens plus CPU decode latency, writing ``summary_0143.json``.
Re-run after editing:
    python notebooks/_build_base_v2_0143.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "base_v2_0143.ipynb"

BASE = {
    "CB_BACKBONE": "hybrid", "CB_D": "512", "CB_L": "8", "CB_HEADS": "8", "CB_ATTN_EVERY": "3",
    "CB_WINDOW": "512", "CB_B": "32", "CB_S": "1024", "CB_STEPS": "30000", "CB_LR": "3e-4",
    "CB_WARMUP": "2000", "CB_EVAL": "20", "CB_GRAD_CKPT": "1", "CB_HEALTH": "0", "CB_GEN": "0",
    "CB_CKPT_EVERY": "1000", "CB_HELD": "1", "CB_HELD_EVERY": "2500", "CB_MINGRU_TRITON": "1",
    "CB_HIGHWAY": "off",
}
ARMS = {
    "off": {},
    "gqa_anchor": {
        "CB_KV_HEADS": "2", "CB_ANCHOR_EVERY": "3", "CB_ANCHOR_WINDOW": "2048",
        "CB_CONV": "4", "CB_OUT_GATE": "silu",
    },
    "v2_tied": {
        "CB_KV_HEADS": "2", "CB_ANCHOR_EVERY": "3", "CB_ANCHOR_WINDOW": "2048",
        "CB_CONV": "4", "CB_OUT_GATE": "silu", "CB_TIE_EMBED": "1", "CB_FFN_MULT": "3",
    },
}
SEEDS = [0, 1]


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0143: Base-v2 backbone bake-off (GQA + long-range anchors + MinGRU v2 + tied head)

**The question.** On the exact same `token_cache_base` corpus and 128k byte-level BPE as `0107` / H-D4,
do grouped-query attention (`8Q / 2KV`), a long-range anchor layer (every 3rd attention layer, window `2048`),
the `0108` Arm-3 MinGRU v2 block (`conv=4, out_gate="silu"`, keeping `RMSNorm`), and tied input/output embeddings
(funding `ffn_mult=3`) improve held-out bpc and extend needle recall past `512` tokens?

**The runs.** Six runs: `off`, `gqa_anchor`, and `v2_tied`, each with seeds `0` and `1`
(`d=512, L=8, B=32, S=1024, 30,000 steps = 0.98B tokens, lr=3e-4, warmup=2,000`).
Every run holds out each shard's tail (`CB_HELD=1`, scored every `2,500` steps).

**Then** the needle probe on each checkpoint at **`256, 512, 1024, 2048`** tokens (with shuffled and untrained controls)
plus a summary reporting held bpc, spikes/divergence, needle recall, trainable params, KV-ring floats, and CPU `step()` ms/token.
Resumable by run via `.done` files and checkpoints every `1,000` steps on Drive.
"""),
    code(r"""
# --- 1. setup: clone, deps, Drive ---
import os, sys, subprocess, time, json
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers numpy
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
!cd /content/CubbyLLM && git log --oneline -1
!nvidia-smi --query-gpu=name,memory.total --format=csv
"""),
    code(r"""
# --- 2. paths; stage token_cache_base to local disk ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CACHE_DRV = f'{DRIVE}/token_cache_base'
CACHE     = '/content/token_cache_base'
TOKENIZER = f'{CACHE_DRV}/tokenizer/grillcheese_bbpe128k.json'
RUNS      = f'{DRIVE}/runs/base_v2_0143'
os.makedirs(RUNS, exist_ok=True)
assert os.path.exists(TOKENIZER), TOKENIZER
!mkdir -p {CACHE} && rsync -a --info=progress2 --exclude 'desktop.ini' --exclude '* (*)*' {CACHE_DRV}/ {CACHE}/
!du -sh {CACHE} && ls {CACHE}
assert os.path.exists(f'{CACHE}/_holdout.json'), 'the cache has no _holdout.json'

def stream(cmd, env, log):
    with open(log, 'a', encoding='utf-8', buffering=1) as f:
        f.write(f"\n=== {time.strftime('%F %T')} {' '.join(cmd[2:])}\n")
        p = subprocess.Popen(cmd, cwd=REPO, env={**os.environ, **env}, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:
            print(line, end=''); f.write(line)
        p.wait()
    assert p.returncode == 0, f'exit {p.returncode}'
"""),
    code(r"""
# --- 3. kernel check: fused Triton scan vs torch path on MinGRU v1 and v2 (Arm 3) ---
import torch
sys.path.insert(0, REPO)
from cubbyllm.model.backbone import mingru, highway
from cubbyllm.model.backbone.mingru_triton import AVAILABLE
KERNEL = False
try:
    assert AVAILABLE, 'triton is not installed'
    torch.manual_seed(0)
    for mix in (mingru._MinGRUMixer(512), highway.HighwayMixer(512, conv=4, out_gate='silu', gated=False)):
        mix = mix.cuda()
        x = torch.randn(2, 1024, 512, device='cuda', requires_grad=True)
        outs = []
        for on in (True, False):
            mingru.TRITON = on
            x.grad = None; mix.zero_grad()
            y = mix(x); y.float().square().mean().backward()
            outs.append((y.detach().float(), x.grad.clone()))
        (y1, g1), (y0, g0) = outs
        assert torch.allclose(y1, y0, atol=1e-3, rtol=1e-3), (y1 - y0).abs().max()
        assert torch.allclose(g1, g0, atol=1e-4, rtol=1e-2), (g1 - g0).abs().max()
        print(type(mix).__name__, 'kernel = torch path: out', float((y1 - y0).abs().max()), 'grad', float((g1 - g0).abs().max()))
    KERNEL = True
except Exception as e:
    print('KERNEL CHECK FAILED; using torch path for all six runs:', repr(e))
mingru.TRITON = False
SCAN = 'triton' if KERNEL else 'torch'
print('scan for all six runs:', SCAN)
"""),
    code(r"""
# --- 4. train helper for the six runs ---
BASE = __BASE__
ARMS = __ARMS__
SEEDS = __SEEDS__
RUN_ORDER = [(a, s) for s in SEEDS for a in ARMS]

def train(arm, seed):
    name = f'{arm}_s{seed}'
    ckpt = f'{RUNS}/{name}.pt'
    if os.path.exists(f'{ckpt}.done'):
        print(name, 'done:', open(f'{ckpt}.done').read()); return
    env = dict(BASE, **ARMS[arm], CB_SEED=str(seed), CB_CKPT=ckpt, CB_CORPUS=CACHE, CUBBY_SPM=TOKENIZER,
               CB_MINGRU_TRITON='1' if KERNEL else '0')
    t0 = time.time()
    stream([sys.executable, '-u', 'validation/train_colab.py'], env, f'{RUNS}/{name}.log')
    held = json.load(open(f'{ckpt}.held.json'))
    done = {'minutes': round((time.time() - t0) / 60, 1), 'manifest': held['manifest'],
            'held_bpc': held['evals'][-1]['bpc'], 'held_ce': held['evals'][-1]['ce'], 'scan': SCAN,
            'done': time.strftime('%F %T')}
    open(f'{ckpt}.done', 'w').write(json.dumps(done))
    print(f'== {name}: {done}')
"""),
    code(r"""
# --- 5. run all six arms (off_s0 first as timing reference) ---
for arm, seed in RUN_ORDER:
    train(arm, seed)
"""),
    code(r"""
# --- 6. needle recall at 256, 512, 1024, and 2048 tokens ---
for arm, seed in RUN_ORDER:
    name = f'{arm}_s{seed}'
    out = f'{RUNS}/needle_{name}.json'
    if os.path.exists(out):
        print(name, 'needle done'); continue
    env = dict(CB_CKPT=f'{RUNS}/{name}.pt', CB_CORPUS=CACHE, CUBBY_SPM=TOKENIZER,
               CB_LENGTHS='256,512,1024,2048', CB_OUT=out)
    stream([sys.executable, '-u', 'validation/exp_needle_recall.py'], env, f'{RUNS}/needle_{name}.log')
"""),
    code(r"""
# --- 7. summary: held bpc, spikes, needle 256/512/1024/2048, params, KV floats, CPU step latency ---
sys.path.insert(0, f'{REPO}/validation')
import train_held, exp_needle_recall as nr

def _kv_floats(state):
    total = 0
    for s in state:
        if isinstance(s, tuple) and len(s) >= 2:
            total += int(s[0].numel() + s[1].numel())
    return total

def _cpu_step_ms(meta, n_tok=32):
    m, _, _, _, _ = nr.build(meta, torch.device('cpu'))
    m.eval() if hasattr(m, 'eval') else None
    x = torch.randint(0, int(meta['vocab']), (1,))
    state = None
    with torch.no_grad():
        for _ in range(4):
            _, state = m.step(x, state)
        kv = _kv_floats(state.get('bb', state.get('mix', [])))
        t0 = time.perf_counter()
        for _ in range(n_tok):
            _, state = m.step(x, state)
        ms = (time.perf_counter() - t0) * 1000.0 / n_tok
    return sum(p.numel() for p in m.parameters()), kv, round(ms, 2)

rows = {}
for arm, seed in RUN_ORDER:
    name = f'{arm}_s{seed}'
    done = json.load(open(f'{RUNS}/{name}.pt.done'))
    meta = json.load(open(f'{RUNS}/{name}.pt.held.json'))['meta']
    steps = {}
    for line in open(f'{RUNS}/{name}.pt.steps.tsv'):
        s, loss, g = line.rstrip('\n').split('\t')
        steps[int(s)] = (float(loss), float(g) if g else None)
    losses = [steps[k][0] for k in sorted(steps)]
    grads = sorted((v[1] for v in steps.values() if v[1] is not None), reverse=True)
    nd = json.load(open(f'{RUNS}/needle_{name}.json'))['tables']
    trained = nd['TRAINED MODEL']
    mean = lambda t, ln: round(sum(v for k, v in t[ln].items()) / len(t[ln]), 4)
    n_params, kv_floats, cpu_ms = _cpu_step_ms(meta)
    rows[name] = {
        **done, 'meta': meta, 'params': n_params, 'kv_floats': kv_floats, 'cpu_step_ms': cpu_ms,
        'steps_logged': len(losses), **train_held.spikes(losses), 'top_grad_norms': grads[:5],
        'needle_256': mean(trained, '256'), 'needle_512': mean(trained, '512'),
        'needle_1024': mean(trained, '1024'), 'needle_2048': mean(trained, '2048'),
        'needle': nd,
    }
    print(f"{name:14s} bpc {done['held_bpc']:.4f}  params {n_params:,}  kv {kv_floats:,}  "
          f"n256 {rows[name]['needle_256']:.3f} n512 {rows[name]['needle_512']:.3f} "
          f"n1024 {rows[name]['needle_1024']:.3f} n2048 {rows[name]['needle_2048']:.3f}  "
          f"cpu {cpu_ms:.2f}ms  {done['minutes']}m")
assert len({r['manifest'] for r in rows.values()}) == 1, 'runs did not read the same cache'
json.dump(rows, open(f'{RUNS}/summary_0143.json', 'w'), indent=1)
print('-> summary written to', f'{RUNS}/summary_0143.json')
"""),
]

for c in CELLS:
    if c["cell_type"] == "code":
        c["source"] = _src(
            "".join(c["source"])
            .replace("__BASE__", json.dumps(BASE))
            .replace("__ARMS__", json.dumps(ARMS))
            .replace("__SEEDS__", json.dumps(SEEDS))
        )

nb = {
    "cells": CELLS,
    "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                 "kernelspec": {"display_name": "Python 3", "name": "python3"}},
    "nbformat": 4,
    "nbformat_minor": 0,
}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
