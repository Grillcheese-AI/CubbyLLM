"""Generate highway_0107.ipynb: order 0107 -- highway gates in place of the MinGRU layers' norms, a matched A/B at
H-D4's shape. Six runs (``CB_HIGHWAY`` off, mixer, both; seeds 0 and 1) of 30,000 steps on ``token_cache_base``, then
the needle probe on each checkpoint at 256, 512 and 1,024 tokens, then a summary the gate reads. Re-run after editing:
    python notebooks/_build_highway_0107.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "highway_0107.ipynb"

# H-D4's settings, read from notebooks/_build.py at b0c30e2a (2026-08-04): only CB_HIGHWAY and CB_SEED change between
# the six runs. The health probe and the samples are off: they print, they do not train, and they cost card time.
BASE = {"CB_BACKBONE": "hybrid", "CB_D": "512", "CB_L": "8", "CB_HEADS": "8", "CB_ATTN_EVERY": "3",
        "CB_WINDOW": "512", "CB_B": "32", "CB_S": "1024", "CB_STEPS": "30000", "CB_LR": "3e-4",
        "CB_WARMUP": "2000", "CB_EVAL": "20", "CB_GRAD_CKPT": "1", "CB_HEALTH": "0", "CB_GEN": "0",
        "CB_CKPT_EVERY": "1000", "CB_HELD": "1", "CB_HELD_EVERY": "2500", "CB_MINGRU_TRITON": "1"}
ARMS = ["off", "mixer", "both"]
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
# Order 0107: highway gates in place of the norms (H-D6)

**The question.** A highway gate on a MinGRU layer's output, `y = o * f(x) + (1 - o) * x` with
`o = sigmoid(W_o x + b_o)`, in place of the layer's pre-norm and residual: does the trunk learn as well?
The gate reads only the layer's input, so the scan and the fixed decode state do not change.

**The runs.** Six runs at H-D4's shape and settings: d 512, L 8, attention every third layer, window 512, batch 32,
sequence 1,024, 30,000 steps (0.98B tokens), lr 3e-4, warmup 2,000. They are `off` (today's block, the
reference), `mixer` and `both`, each with seeds 0 and 1. All read `token_cache_base` (the order's corpus section).
Each run holds every shard's tail out of training and scores held bpc on it every 2,500 steps and at the end. Each
also logs every step's loss and gradient norm.

**Then** the needle probe on each checkpoint at 256, 512 and 1,024 tokens, with its shuffled and untrained controls.
The summary cell reads everything back; Code B applies the gate at home.

**The scan:** every run uses the fused Triton scan (`CB_MINGRU_TRITON=1`, Nick's addition); the gate stays outside
the kernel. Cell 3 checks the kernel on this card against the torch path, through the gated mixer too. If it fails,
all six runs use the torch path, and each run's `.done` file says which scan it used.

**Resumable by run:** a finished run has its `.done` file and is skipped; a run in progress resumes from its last
checkpoint (every 1,000 steps). **Cowork:** after cell 5 (the first run), say in the inbox how long it took before
starting cell 6.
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
# --- 2. paths; the cache staged to the local disk (random reads off Drive are ~30x slower) ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CACHE_DRV = f'{DRIVE}/token_cache_base'
CACHE     = '/content/token_cache_base'
TOKENIZER = f'{CACHE_DRV}/tokenizer/grillcheese_bbpe128k.json'
RUNS      = f'{DRIVE}/runs/highway_0107'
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
# --- 3. the kernel on this card: the fused scan against the torch path, today's mixer and the gated one ---
import torch
sys.path.insert(0, REPO)
from cubbyllm.model.backbone import mingru, highway
from cubbyllm.model.backbone.mingru_triton import AVAILABLE
KERNEL = False
try:
    assert AVAILABLE, 'triton is not installed'
    torch.manual_seed(0)
    for mix in (mingru._MinGRUMixer(512), highway.HighwayMixer(512)):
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
    print('THE KERNEL DOES NOT RUN HERE; all six runs use the torch path:', repr(e))
mingru.TRITON = False
SCAN = 'triton' if KERNEL else 'torch'
print('scan for all six runs:', SCAN)
"""),
    code(r"""
# --- 4. the six runs ---
BASE = __BASE__
ARMS, SEEDS = __ARMS__, __SEEDS__
RUN_ORDER = [(a, s) for s in SEEDS for a in ARMS]          # off_s0 first: the reference, and the time Cowork reports

def train(arm, seed):
    name = f'{arm}_s{seed}'
    ckpt = f'{RUNS}/{name}.pt'
    if os.path.exists(f'{ckpt}.done'):
        print(name, 'done:', open(f'{ckpt}.done').read()); return
    env = dict(BASE, CB_HIGHWAY=arm, CB_SEED=str(seed), CB_CKPT=ckpt, CB_CORPUS=CACHE, CUBBY_SPM=TOKENIZER,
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
# --- 5. the first run alone: off, seed 0 (Cowork: report its time in the inbox before cell 6) ---
train('off', 0)
"""),
    code(r"""
# --- 6. the other five ---
for arm, seed in RUN_ORDER[1:]:
    train(arm, seed)
"""),
    code(r"""
# --- 7. the needle probe on each checkpoint: 256, 512, 1,024 tokens, with the shuffled and untrained controls ---
for arm, seed in RUN_ORDER:
    name = f'{arm}_s{seed}'
    out = f'{RUNS}/needle_{name}.json'
    if os.path.exists(out):
        print(name, 'needle done'); continue
    env = dict(CB_CKPT=f'{RUNS}/{name}.pt', CB_CORPUS=CACHE, CUBBY_SPM=TOKENIZER, CB_LENGTHS='256,512,1024',
               CB_OUT=out)
    stream([sys.executable, '-u', 'validation/exp_needle_recall.py'], env, f'{RUNS}/needle_{name}.log')
"""),
    code(r"""
# --- 8. the summary: held bpc, spikes and divergence, needle at 256 / 512, time; the gate is applied at home ---
sys.path.insert(0, f'{REPO}/validation')
import train_held
rows = {}
for arm, seed in RUN_ORDER:
    name = f'{arm}_s{seed}'
    done = json.load(open(f'{RUNS}/{name}.pt.done'))
    steps = {}
    for line in open(f'{RUNS}/{name}.pt.steps.tsv'):           # a resumed run may repeat steps: the last one counts
        s, loss, g = line.rstrip('\n').split('\t')
        steps[int(s)] = (float(loss), float(g) if g else None)
    losses = [steps[k][0] for k in sorted(steps)]
    grads = sorted((v[1] for v in steps.values() if v[1] is not None), reverse=True)
    nd = json.load(open(f'{RUNS}/needle_{name}.json'))['tables']
    trained = nd['TRAINED MODEL']
    mean = lambda t, ln: round(sum(v for k, v in t[ln].items()) / len(t[ln]), 4)
    rows[name] = {**done, 'steps_logged': len(losses), **train_held.spikes(losses), 'top_grad_norms': grads[:5],
                  'needle_256': mean(trained, '256'), 'needle_512': mean(trained, '512'),
                  'needle_1024_by_depth': trained['1024'], 'needle': nd}
    print(f"{name:9s} held bpc {done['held_bpc']:.4f}  spikes {rows[name]['spikes']:3d}  diverged {rows[name]['diverged']}"
          f"  needle 256 {rows[name]['needle_256']:.3f} 512 {rows[name]['needle_512']:.3f}  {done['minutes']} min")
assert len({r['manifest'] for r in rows.values()}) == 1, 'the six runs did not read the same cache'
json.dump(rows, open(f'{RUNS}/summary_0107.json', 'w'), indent=1)
print('-> tell Code B: the summary is', f'{RUNS}/summary_0107.json')
"""),
]

for c in CELLS:
    if c["cell_type"] == "code":
        c["source"] = _src("".join(c["source"]).replace("__BASE__", json.dumps(BASE))
                           .replace("__ARMS__", json.dumps(ARMS)).replace("__SEEDS__", json.dumps(SEEDS)))

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
