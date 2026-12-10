"""Generate more_tokens_0109.ipynb: order 0109, the 450M (arm A) to Chinchilla (Nick, 2026-12-08: 20 tokens a
parameter; arm B dropped): 576.2M parameters x 20 = 11.52B tokens, of which 6.60B are seen (run 1 2.77B, the
continuation to its stable_end 3.83B), so 4.92B here: 25,025 steps of 196,608. On a fresh slice of the pinned cache
(`token_cache_c3`). Thin notebook; the logic is validation/train_base.py. The slice carries the 13 sources (blocks
neither earlier run read, held-out tails byte for byte the same) at 62% of the draw (at most one pass of any shard
over 1M tokens) and four shards at fixed shares, each read apart (`CB_SHARE_JSON`): entities 30% (Wikidata, wider
coverage: Nick), plans 5% (order 0115: TinyGSM's plans as the emitter's step rows; Nick took it from math,
now 0, still read apart), chat 3%, convs 0.04%. Re-run after
editing:
    python notebooks/_build_more_tokens_0109.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "more_tokens_0109.ipynb"

SEEN, PARAMS, TOKENS_PER_STEP = 2_770_000_000 + 3_833_856_000, 576_200_000, 196_608
STEPS = round((20 * PARAMS - SEEN) / TOKENS_PER_STEP)          # 25,025
SHARES = {"entities": 0.30, "math": 0.0, "plans": 0.05, "chat": 0.03, "convs": 0.0004}   # 0115 (Nick: "a"): plans takes math's 5%
COMMON = dict(CB_D="1024", CB_HEADS="4", CB_WINDOW="512", CB_ATTN_EVERY="3", CB_S="1024",
              CB_TOKENS_PER_STEP="196608", CB_LR="3e-4", CB_BETA2="0.95", CB_WD="0.1", CB_CLIP="1.0",
              CB_WARMUP="100", CB_DECAY_FRAC="0.2", CB_STEPS=str(STEPS), CB_HOURS="60", CB_SEED="9", CB_EVAL="250", CB_GEN="500",
              CB_CKPT_MIN="45", CB_STABLE_END="1", CB_EVAL_START="1", CB_SHARE_JSON=json.dumps(SHARES))
ARMS = {"A": dict(CB_L="32", CB_NAME="more_A", init="runs/base450m_cont/base450m_cont_stable_end.pt")}


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md("""
# Order 0109: more tokens, the 450M to Chinchilla (20 tokens a parameter)

**The 450M** (576.2M parameters) continues `base450m_cont_stable_end` (before its decay) for {STEPS:,} steps of
196,608 tokens = {B:.2f}B, bringing it to 20 tokens a parameter (Nick, 2026-12-08; the grown
arm dropped: it would need ~19.5B). On `token_cache_c3`: the pinned cache's 13 sources from blocks neither earlier run
read, their held-out tails byte for byte the same as both earlier caches, so the held-out mix is comparable to today's
2.2265. Shares of the draw, each read apart: `entities` {E:.0%} (Wikidata: every labelled, described
entity, its dates, era and facts; held-out entities never trained), `plans` 5% (0115: TinyGSM's plans in the
emitter's step rows, every value the VM's; `math` 0, its held-out still read), `chat` 3%, `convs` 0.04%; the 13
sources 62%.

Today's recipe: lr 3e-4 (warmup 100), the decay the last 20% of the steps, beta2 0.95, weight decay 0.1, clip 1.0,
S = 1,024, `CB_STEPS` fixed (the step count, not the hours). Step 0 is evaluated before training (`CB_EVAL_START=1`).
~22 h at the G4's 64k tok/s, ~30 h at an A100's 46k: 2-3 sessions. **Run cells 1-4; rerun cell 4 in every session; cell 5 reads the
run, cell 6 the needle and the era probe on the final.**
""".format(STEPS=STEPS, B=STEPS * TOKENS_PER_STEP / 1e9, E=SHARES['entities'])),
    code(r"""
# --- 1. setup: clone, deps, Drive ---
import os, sys, time, subprocess, signal, json, glob, re
SESSION_T0 = time.time()
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers numpy
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
!cd /content/CubbyLLM && git log --oneline -1
import torch; print('torch', torch.__version__)
assert 'CB_SHARE_JSON' in open(f'{REPO}/validation/train_base.py').read(), 'master has no 0109 flags'
"""),
    code(r"""
# --- 2. paths; the slice staged to the local disk ---
SESSION_H = 24                                          # Colab Pro+; 12 on Pro
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CACHE_DRV = f'{DRIVE}/token_cache_c3'
CACHE     = '/content/token_cache_c3'
TOKENIZER = f'{CACHE}/tokenizer/grillcheese_bbpe128k.json'
os.makedirs(CACHE, exist_ok=True)
!rsync -a --info=progress2 --exclude 'desktop.ini' --exclude '* (*)*' {CACHE_DRV}/ {CACHE}/
names = sorted(json.load(open(f'{CACHE_DRV}/_sizes.json')))
bad = [n for n in names if not os.path.exists(f'{CACHE}/{n}.u32')
       or os.path.getsize(f'{CACHE}/{n}.u32') != os.path.getsize(f'{CACHE_DRV}/{n}.u32')]
assert not bad, f'missing or short, rerun this cell: {bad}'
assert {'entities', 'math', 'plans', 'chat', 'convs'} <= set(names), names
if not os.path.exists(TOKENIZER):
    os.makedirs(os.path.dirname(TOKENIZER), exist_ok=True)
    !cp "{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json" "{TOKENIZER}"
print(len(names), 'shards on local disk, all at full size')
"""),
    code(f"""
# --- 3. config, the card, and a runner that tees the log to Drive ---
COMMON = {json.dumps(COMMON, indent=1)}
ARMS = {json.dumps(ARMS, indent=1)}
ARM = 'A'
arm = dict(ARMS[ARM]); INIT = f"{{DRIVE}}/{{arm.pop('init')}}"
RUN_DIR = f"{{DRIVE}}/runs/{{arm['CB_NAME']}}"
os.makedirs(RUN_DIR, exist_ok=True)
assert os.path.exists(INIT), INIT
BASE = dict(COMMON, **arm, CUBBY_SPM=TOKENIZER, CB_CORPUS=CACHE, CB_DRIVE_DIR=RUN_DIR, CB_INIT_FROM=INIT)
props = torch.cuda.get_device_properties(0)
gb = props.total_memory / 2**30
assert gb >= 70, f'{{props.name}}: {{gb:.0f}} GB, micro 32 needs 70'
BASE['CB_MICRO'] = '32'
smem = getattr(props, 'shared_memory_per_block_optin', 0) or (
    160 * 1024 if (props.major, props.minor) in ((8, 0), (9, 0), (10, 0)) else 0)
if smem < 114688:
    BASE['CB_NO_FLEX'] = '1'
print(ARM, props.name, f'{{gb:.0f}} GB, micro', BASE['CB_MICRO'], 'from', INIT)

def run(env_extra, log_name):
    env = dict(os.environ, **BASE, **env_extra)
    p = None
    try:
        with open(f'{{RUN_DIR}}/{{log_name}}', 'a', encoding='utf-8', buffering=1) as f:
            f.write(f"\\n=== {{time.strftime('%F %T')}} " + ' '.join(f'{{k}}={{v}}' for k, v in sorted(env_extra.items())) + '\\n')
            p = subprocess.Popen([sys.executable, '-u', 'validation/train_base.py'], cwd=REPO, env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for line in p.stdout:
                print(line, end=''); f.write(line)
            p.wait()
    finally:
        if p and p.poll() is None:                       # a stopped cell: the script saves first
            p.send_signal(signal.SIGINT)
            try:
                p.wait(timeout=600)
            except subprocess.TimeoutExpired:
                p.terminate()
"""),
    code(r"""
# --- 4. the run: rerun in every session (it resumes from the newest Drive slot) ---
left_h = SESSION_H - 0.4 - (time.time() - SESSION_T0) / 3600
print(f'{left_h:.1f} h left in this session: hard stop after {left_h - 0.3:.1f} h')
run(dict(CB_WALL_H=f'{left_h - 0.3:.2f}'), 'train.log')
"""),
    code(r"""
# --- 5. the readout against the order's lines (any time; the lines count at the end) ---
TODAY_MIX, LINE_A, COPY_MAX = 2.2265, 0.03, 1.255
def vals(name):
    p = f'{DRIVE}/runs/{name}/{name}_metrics.jsonl'
    return [r for r in (json.loads(l) for l in open(p) if l.strip()) if 'val' in r] if os.path.exists(p) else []
ends = {}
SRC = {'A': ('base450m_cont', 19531)}     # each start: its run and stable_end step
for a, name in (('A', 'more_A'),):
    v = vals(name)
    if not v:
        print(a, 'not started'); continue
    first, last = v[0], v[-1]
    run_name, s_end = SRC[a]                              # the start check: step 0 on the same tails as the log
    logged = [r for r in vals(run_name) if r['step'] <= s_end][-1]
    shared = [k for k in first['val'] if not k.startswith('_') and k in logged['val']
              and k not in ('entities', 'math', 'plans', 'chat', 'convs')]
    worst = max(abs(first['val'][k] - logged['val'][k]) for k in shared)
    print(f"arm {a} start check: step 0 against {run_name}'s log at step {logged['step']:,}, {len(shared)} sources, "
          f"largest difference {worst:.4f} -> {'LOADS RIGHT' if worst <= 0.02 else 'CHECK THE LOAD'}")
    ends[a] = last['val']['_mix']
    print(f"arm {a}: step {last['step']:,}  mix {last['val']['_mix']:.4f} (start {first['val']['_mix']:.4f})  "
          f"copy {last['val']['_copy']:.3f}")
    for s in ('entities', 'math', 'plans', 'chat', 'convs'):
        print(f"   {s:9s} held-out {first['val'][s]:.4f} at step {first['step']} -> {last['val'][s]:.4f}")
    for k in sorted(k for k in last['val'] if not k.startswith('_') and k not in ('entities', 'math', 'plans', 'chat', 'convs')):
        print(f"   {k:16s} {last['val'][k]:.4f}")
if 'A' in ends:
    m = ends['A']
    print('arm A against today:', 'BETTER' if m <= TODAY_MIX - LINE_A else 'AS GOOD' if abs(m - TODAY_MIX) <= LINE_A else 'WORSE',
          f'({m - TODAY_MIX:+.4f}); copy at most {COPY_MAX}: the needle and the era probe in cell 8')
"""),
    code(r"""
# --- 6. the final: the needle at 512 / 1,024 and the era probe on 1,000 held-out entities ---
for a, name, lengths in (('A', 'more_A', '512,1024'),):
    final = f'{DRIVE}/runs/{name}/{name}_final.pt'
    if not os.path.exists(final):
        print(a, 'has no final yet'); continue
    for script, out, extra in (('exp_needle_recall.py', f'needle_{name}.json', dict(CB_LENGTHS=lengths)),
                               ('era_probe_0109.py', f'era_probe_{name}.json', dict(CB_PROBE=f'{CACHE}/entities_probe.jsonl'))):
        out = f'{DRIVE}/runs/{name}/{out}'
        if os.path.exists(out):
            print(a, script, 'done:', out); continue
        env = dict(os.environ, CB_CKPT=final, CB_CORPUS=CACHE, CUBBY_SPM=TOKENIZER, CB_OUT=out, **extra)
        subprocess.run([sys.executable, '-u', f'validation/{script}'], cwd=REPO, env=env, check=True)
"""),
]

nb = {"cells": CELLS,
      "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "machine_shape": "hm", "gpuType": "A100"},
                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 5}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT.name, f"({len(CELLS)} cells)")
