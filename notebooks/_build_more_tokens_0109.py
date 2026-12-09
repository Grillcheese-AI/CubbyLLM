"""Generate more_tokens_0109.ipynb: order 0109, the 450M (arm A) and the grown model (arm B) on a fresh slice of the
pinned cache (`token_cache_c3`), 20 A100-hours each, arm A first. Thin notebook; the logic is validation/train_base.py.
The slice carries the 13 sources (blocks neither earlier run read, held-out tails byte for byte the same) and four
shards at fixed shares, each read apart (`CB_SHARE_JSON`): entities 3%, math 5%, chat 3%, convs 0.04%. Re-run after
editing:
    python notebooks/_build_more_tokens_0109.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "more_tokens_0109.ipynb"

SHARES = {"entities": 0.03, "math": 0.05, "chat": 0.03, "convs": 0.0004}
COMMON = dict(CB_D="1024", CB_HEADS="4", CB_WINDOW="512", CB_ATTN_EVERY="3", CB_S="1024",
              CB_TOKENS_PER_STEP="196608", CB_LR="3e-4", CB_BETA2="0.95", CB_WD="0.1", CB_CLIP="1.0",
              CB_WARMUP="100", CB_DECAY_FRAC="0.2", CB_HOURS="20", CB_SEED="9", CB_EVAL="250", CB_GEN="500",
              CB_CKPT_MIN="45", CB_STABLE_END="1", CB_EVAL_START="1", CB_SHARE_JSON=json.dumps(SHARES))
ARMS = {"A": dict(CB_L="32", CB_NAME="more_A", init="runs/base450m_cont/base450m_cont_stable_end.pt"),
        "B": dict(CB_L="64", CB_FFN_MULT="4", CB_MEM_EVERY="4", CB_FUSED_CE="1", CB_GRAD_CKPT="1", CB_NAME="more_B",
                  init="runs/grow_mem_grown/grow_mem_grown_stable_end.pt")}


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md("""
# Order 0109: more tokens, the 450M (arm A) and the grown model (arm B), 20 A100-hours each

**Arm A** continues `base450m_cont_stable_end` (the 450M before its decay); **arm B** continues
`grow_mem_grown_stable_end` (depth x2 + FFN x2, a memory read every 4th of 64 layers, 1.36B). Both on `token_cache_c3`:
the pinned cache's 13 sources from blocks neither earlier run read (6.68B tokens, at most 1 epoch of any shard over 1M
tokens in arm A's hours), their held-out tails byte for byte the same as both earlier caches, so the held-out mix is
comparable to today's 2.2265. Four shards at fixed shares, each read apart: `entities` 3% (the who's-who from Wikidata,
held-out entities never trained), `math` 5% (Nemotron-CC-Math 4plus), `chat` 3% (Nemotron instruction following),
`convs` 0.04% (0079's chats).

Today's base recipe: lr 3e-4 (warmup 100), the decay the last 20% of the arm's hours, beta2 0.95, weight decay 0.1,
clip 1.0, S = 1,024, 196,608 tokens a step, `CB_HOURS=20` (equal hours, not equal tokens). Step 0 is evaluated before
training (`CB_EVAL_START=1`): the start's `entities` loss. **Arm A first; arm B after arm A's readout.** Arm B: report
its speed in the first 30 minutes in the inbox before the rest of its hours run. **Set `ARM` in cell 2, run cells
1-6 (cell 5 only for arm B), rerun cell 6 in every session; cell 7 reads both arms.**
"""),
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
    code("""
# --- 2. the arm: 'A' (the 450M, first) or 'B' (the grown model, after arm A's readout) ---
ARM = 'A'
assert ARM in ('A', 'B'), ARM
"""),
    code(r"""
# --- 3. paths; the slice staged to the local disk ---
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
assert {'entities', 'math', 'chat', 'convs'} <= set(names), names
if not os.path.exists(TOKENIZER):
    os.makedirs(os.path.dirname(TOKENIZER), exist_ok=True)
    !cp "{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json" "{TOKENIZER}"
print(len(names), 'shards on local disk, all at full size')
"""),
    code(f"""
# --- 4. config, the card, and a runner that tees the log to Drive ---
COMMON = {json.dumps(COMMON, indent=1)}
ARMS = {json.dumps(ARMS, indent=1)}
arm = dict(ARMS[ARM]); INIT = f"{{DRIVE}}/{{arm.pop('init')}}"
RUN_DIR = f"{{DRIVE}}/runs/{{arm['CB_NAME']}}"
os.makedirs(RUN_DIR, exist_ok=True)
assert os.path.exists(INIT), INIT
BASE = dict(COMMON, **arm, CUBBY_SPM=TOKENIZER, CB_CORPUS=CACHE, CB_DRIVE_DIR=RUN_DIR, CB_INIT_FROM=INIT)
props = torch.cuda.get_device_properties(0)
gb = props.total_memory / 2**30
if ARM == 'A':
    assert gb >= 70, f'{{props.name}}: {{gb:.0f}} GB, micro 32 needs 70'
    BASE['CB_MICRO'] = '32'
else:
    BASE['CB_MICRO'] = '8'                                # cell 5 measures the largest that fits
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
# --- 5. arm B only, first session: the largest micro that fits, measured (with recompute and the memory reads) ---
BENCH = f'{RUN_DIR}/bench.json'
if ARM == 'B' and os.path.exists(BENCH):
    BASE['CB_MICRO'] = str(json.load(open(BENCH))['micro']); print('reusing', BENCH, BASE['CB_MICRO'])
elif ARM == 'B' and not glob.glob(f'{RUN_DIR}/*_slot*.pt'):
    env = dict(os.environ, **BASE, CB_MODE='bench', CB_BENCH_MICRO='8,16,24,32')
    out = subprocess.run([sys.executable, '-u', 'validation/train_base.py'], cwd=REPO, env=env,
                         capture_output=True, text=True).stdout
    print(out[-3000:])
    rows = [dict(micro=int(m[1]), tps=float(m[2].replace(',', '')), peak=float(m[3])) for m in
            re.finditer(r'micro\s+(\d+):.*?([\d,]+) tok/s.*?peak\s+([\d.]+) GB', out)]
    fits = [r for r in rows if r['peak'] < 0.92 * gb]
    best = max(fits, key=lambda r: r['micro'])
    json.dump(best, open(BENCH, 'w')); BASE['CB_MICRO'] = str(best['micro'])
    print('arm B runs micro', best['micro'], f"({best['tps']:,.0f} tok/s, {best['peak']} GB)")
"""),
    code(r"""
# --- 6. the run: rerun in every session (it resumes from the newest Drive slot) ---
left_h = SESSION_H - 0.4 - (time.time() - SESSION_T0) / 3600
print(f'{left_h:.1f} h left in this session: hard stop after {left_h - 0.3:.1f} h')
run(dict(CB_WALL_H=f'{left_h - 0.3:.2f}'), 'train.log')
"""),
    code(r"""
# --- 7. the readout: both arms against the order's lines (any time; the lines count at each arm's end) ---
TODAY_MIX, LINE_A, COPY_MAX = 2.2265, 0.03, 1.255
def vals(name):
    p = f'{DRIVE}/runs/{name}/{name}_metrics.jsonl'
    return [r for r in (json.loads(l) for l in open(p) if l.strip()) if 'val' in r] if os.path.exists(p) else []
ends = {}
for a, name in (('A', 'more_A'), ('B', 'more_B')):
    v = vals(name)
    if not v:
        print(a, 'not started'); continue
    first, last = v[0], v[-1]
    ends[a] = last['val']['_mix']
    print(f"arm {a}: step {last['step']:,}  mix {last['val']['_mix']:.4f} (start {first['val']['_mix']:.4f})  "
          f"copy {last['val']['_copy']:.3f}")
    for s in ('entities', 'math', 'chat', 'convs'):
        print(f"   {s:9s} held-out {first['val'][s]:.4f} at step {first['step']} -> {last['val'][s]:.4f}")
    for k in sorted(k for k in last['val'] if not k.startswith('_') and k not in ('entities', 'math', 'chat', 'convs')):
        print(f"   {k:16s} {last['val'][k]:.4f}")
if 'A' in ends:
    m = ends['A']
    print('arm A against today:', 'BETTER' if m <= TODAY_MIX - LINE_A else 'AS GOOD' if abs(m - TODAY_MIX) <= LINE_A else 'WORSE',
          f'({m - TODAY_MIX:+.4f}); copy at most {COPY_MAX}: the needle and the era probe in cell 8')
if 'A' in ends and 'B' in ends:
    d = ends['B'] - ends['A']
    print('growth (H-E20 gate 1):', 'PAYS' if d <= 0.02 else 'KILLED' if d > 0.05 else 'between: report, no decision', f'({d:+.4f})')
"""),
    code(r"""
# --- 8. each final: the needle (A at 512 / 1,024; B at 1,024 / 2,048) and the era probe on 1,000 held-out entities ---
for a, name, lengths in (('A', 'more_A', '512,1024'), ('B', 'more_B', '1024,2048')):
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
