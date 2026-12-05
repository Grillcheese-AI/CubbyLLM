"""Generate base_hw_pretrain.ipynb and base_hw_continue.ipynb: order 0108, a new base on the new MinGRU block
(``CB_HIGHWAY=both CB_CONV=4 CB_OUT_GATE=silu``), trained as base450m and base450m_cont were: the same caches, draws,
held-out tails, steps and schedule, every value read from their logs. Thin notebooks; the logic is
validation/train_base.py (CB_STEPS, CB_COMPARE, CB_STOP_AT). Re-run after editing:
    python notebooks/_build_base_hw.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent

# today's two runs, from their logs (validation/logs/base450m_train.log, runs/base450m_cont/train.log) and notebooks
SHAPE = dict(CB_D="1024", CB_L="32", CB_HEADS="4", CB_WINDOW="512", CB_ATTN_EVERY="3", CB_S="1024", CB_MICRO="32",
             CB_BETA2="0.95", CB_WD="0.1", CB_WARMUP="300", CB_DECAY_FRAC="0.2", CB_EVAL="250", CB_GEN="500",
             CB_CKPT_MIN="45",
             # the one change: the new block on the 21 MinGRU layers
             CB_HIGHWAY="both", CB_CONV="4", CB_OUT_GATE="silu",
             # today's runs (2026-09-23 and -29) predate the fused kernel (2026-10-20): the torch log-domain scan
             CB_MINGRU_TRITON="0")
RUNS = {
    "pretrain": dict(
        out="base_hw_pretrain.ipynb", name="base_hw", cache="token_cache_base", ref="base450m_metrics.jsonl",
        env=dict(CB_NAME="base_hw", CB_LR="6e-4", CB_STEPS="21103", CB_SEED="0", CB_TOKENS_PER_STEP="131072",
                 CB_STABLE_END="0", CB_STOP_AT="8000", CB_STOP_MARGIN="0.05"),
        today="run 1: A100 80 GB, micro 32 x accum 4 = 131,072 tokens a step, lr 6e-4 (warmup 300), seed 0, "
              "21,103 steps (sized by hours to this), decay from 16,882, flex attention; held-out mix 2.3615, copy "
              "1.203"),
    "continue": dict(
        out="base_hw_continue.ipynb", name="base_hw_cont", cache="token_cache_cont", ref="base450m_cont_metrics.jsonl",
        env=dict(CB_NAME="base_hw_cont", CB_LR="3e-4", CB_STEPS="24414", CB_SEED="2", CB_TOKENS_PER_STEP="196608",
                 CB_STABLE_END="1"),
        today="run 2: RTX PRO 6000, micro 32 x accum 6 = 196,608 tokens a step (its log; the notebook said 131,072 "
              "but the run that finished was restarted at 196,608: 24,414 steps x 196,608 = 4.80B), lr 3e-4 re-warmed "
              "over 300 steps, seed 2, decay from 19,531, reference attention (CB_NO_FLEX=1 on that card); "
              "held-out mix 2.2265, copy 1.155"),
}


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


def cells(kind, r):
    cont = kind == "continue"
    env = dict(SHAPE, **r["env"])
    head = md(f"""
# Order 0108, {'run 2: the continuation' if cont else 'run 1: pretraining'} of the base on the new block

**The block** on the 21 MinGRU layers (attention layers unchanged): a width-4 causal conv on the value path, a SiLU
output gate, highway gates in place of both norms and residuals; SwiGLU trimmed to 1,024 so the base stays at 576M
(+0.02%). **Everything else is today's** ({r['today']}).

**The scan:** today's runs used the torch log-domain scan (the fused kernel came later), so these do too
(`CB_MINGRU_TRITON=0`). **Attention:** flex where the card has the shared memory, the reference path (the same maths)
where it does not, as today's two runs did. **Micro 32** on every card: the draw is fixed by (seed, step, micro-batch),
so another micro would read other windows; a card under 70 GB stops here.

At every evaluation (every 250 steps) the log prints `[ref]`: today's held-out mix at the same step and the difference.
Samples every 500 steps. **Rerun the run cell in every session**: it resumes from the newest Drive slot.
""" + ("""
**Stop rule (pre-registered):** at step 8,000 (about 1.05B tokens), if the held-out mix is more than 0.05 above today's
(2.6913 there), the run saves, stops, writes `base_hw_stopped.json`, and never resumes. Cowork: report the first hour's
speed in the inbox before going on.
""" if not cont else """
Starts from run 1's final weights (`base_hw_final.pt`), only if run 1 passed its line (held-out mix at most 2.3915).
"""))
    setup = code(r"""
# --- 1. setup: clone, deps, Drive ---
import os, sys, time, subprocess, signal, json, glob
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
assert 'CB_OUT_GATE' in open(f'{REPO}/validation/train_base.py').read(), 'master has no 0108 block: merge agent-b first'
""")
    paths = code(f"""
# --- 2. paths; the cache staged to the local disk; its manifest hash ---
SESSION_H = 24                                          # Colab Pro+; 12 on Pro
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CACHE_DRV = f'{{DRIVE}}/{r['cache']}'
CACHE     = '/content/{r['cache']}'
BASE_CACHE = f'{{DRIVE}}/token_cache_base'
TOKENIZER = f'{{CACHE}}/tokenizer/grillcheese_bbpe128k.json'
RUN_DIR   = f'{{DRIVE}}/runs/{r['name']}'
REF       = f'{{REPO}}/validation/logs/{r['ref']}'      # today's metrics, every evaluation
os.makedirs(RUN_DIR, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
assert os.path.exists(f'{{CACHE_DRV}}/_sizes.json'), CACHE_DRV
!rsync -a --info=progress2 --exclude 'desktop.ini' --exclude '* (*)*' {{CACHE_DRV}}/ {{CACHE}}/

def check_shards():
    names = sorted(json.load(open(f'{{CACHE_DRV}}/_sizes.json')))
    bad = [n for n in names if not os.path.exists(f'{{CACHE}}/{{n}}.u32')
           or os.path.getsize(f'{{CACHE}}/{{n}}.u32') != os.path.getsize(f'{{CACHE_DRV}}/{{n}}.u32')]
    assert not bad, f'missing or short, rerun this cell: {{bad}}'
    return len(names)
print(check_shards(), 'shards on local disk, all at full size')
if not os.path.exists(TOKENIZER):
    os.makedirs(os.path.dirname(TOKENIZER), exist_ok=True)
    !cp "{{BASE_CACHE}}/tokenizer/grillcheese_bbpe128k.json" "{{TOKENIZER}}"
assert os.path.exists(TOKENIZER), TOKENIZER
sys.path.insert(0, f'{{REPO}}/validation')
from base_compare import cache_manifest
print('cache manifest', cache_manifest(CACHE))
""" + ("""same = lambda f: json.load(open(f'{CACHE}/{f}')) == json.load(open(f'{BASE_CACHE}/{f}'))
assert same('_holdout.json') and same('_sizes.json'), 'held-out tails or mix sizes differ from token_cache_base'
print('held-out tails and mix sizes: token_cache_base\\'s, as base450m_cont had')
""" if cont else ""))
    config = code(f"""
# --- 3. config (every value from today's runs' logs), the card's checks, and a runner that tees the log ---
BASE = {json.dumps(env, indent=1)}
BASE.update(CUBBY_SPM=TOKENIZER, CB_CORPUS=CACHE, CB_DRIVE_DIR=RUN_DIR, CB_COMPARE=REF)
""" + ("""INIT = f'{DRIVE}/runs/base_hw/base_hw_final.pt'
rows = [json.loads(l) for l in open(f'{DRIVE}/runs/base_hw/base_hw_metrics.jsonl')]
last = [x for x in rows if 'val' in x][-1]
assert last['step'] == 21103 and last['val']['_mix'] <= 2.3615 + 0.03, \\
    f"run 1 did not pass its line (step {last['step']}, mix {last['val']['_mix']:.4f} > 2.3915): no run 2"
assert os.path.exists(INIT), INIT
BASE['CB_INIT_FROM'] = INIT                              # weights only; ignored once a slot exists
""" if cont else "") + """props = torch.cuda.get_device_properties(0)
gb = props.total_memory / 2**30
assert gb >= 70, f'{props.name} has {gb:.0f} GB: micro 32 does not fit, and another micro reads other windows'
smem = getattr(props, 'shared_memory_per_block_optin', 0) or (
    160 * 1024 if (props.major, props.minor) in ((8, 0), (9, 0), (10, 0)) else 0)
if smem < 114688:
    BASE['CB_NO_FLEX'] = '1'                             # the reference attention: the same maths
print(f"{props.name}, {gb:.0f} GB -> micro 32, {'reference attention' if smem < 114688 else 'flex attention'}")

def run(env_extra, log_name):
    env = dict(os.environ, **BASE, **env_extra)
    p = None
    try:
        with open(f'{RUN_DIR}/{log_name}', 'a', encoding='utf-8', buffering=1) as f:
            f.write(f"\\n=== {time.strftime('%F %T')} " + ' '.join(f'{k}={v}' for k, v in sorted(env_extra.items())) + '\\n')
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
""")
    run_cell = code(f"""
# --- 4. the run: rerun in every session ---
if os.path.exists(f'{{RUN_DIR}}/{r['name']}_stopped.json'):
    print('THE STOP RULE STOPPED THIS RUN:', open(f'{{RUN_DIR}}/{r['name']}_stopped.json').read())
else:
    check_shards()
    left_h = SESSION_H - 0.4 - (time.time() - SESSION_T0) / 3600
    print(f'{{left_h:.1f}} h left in this session: hard stop after {{left_h - 0.3:.1f}} h')
    run(dict(CB_WALL_H=f'{{left_h - 0.3:.2f}}'), 'train.log')
""")
    if cont:
        verdict = """mix, cp = v['_mix'], v['_copy']
verdict = ('BETTER' if mix <= 2.2265 - 0.03 else 'AS GOOD' if abs(mix - 2.2265) <= 0.03 else 'KILL')
if verdict != 'KILL' and cp > 1.255:
    verdict = 'FAIL (copy above 1.255)'
print('gate (the needle in the window is read in cell 6):', verdict)"""
    else:
        verdict = """verdict = 'GO ON to run 2' if v['_mix'] <= 2.3615 + 0.03 else 'STOP: the block costs the base at this scale'
print('after run 1:', verdict)"""
    readout = code(f"""
# --- 5. readout beside today's base, at the last evaluation (any time; the line counts at the end) ---
from base_compare import Reference
ref = Reference(REF)
rows = [json.loads(l) for l in open(f'{{RUN_DIR}}/{r['name']}_metrics.jsonl')]
va = [x for x in rows if 'val' in x]
step, v = va[-1]['step'], va[-1]['val']
s0, t = ref.at(step)
print(f"step {{step:,}} (today's at {{s0:,}})\\n{{'source':16s}} {{'today':>8s}} {{'new':>8s}} {{'diff':>8s}}")
for k in sorted(k for k in v if not k.startswith('_')):
    print(f"{{k:16s}} {{t[k]:8.4f}} {{v[k]:8.4f}} {{v[k] - t[k]:+8.4f}}")
for k in ('_mix', '_copy'):
    print(f"{{k[1:]:16s}} {{t[k]:8.4f}} {{v[k]:8.4f}} {{v[k] - t[k]:+8.4f}}")
if step == {r['env']['CB_STEPS']}:
{chr(10).join('    ' + ln for ln in verdict.split(chr(10)))}
    json.dump({{'step': step, 'final': v, 'today': t, 'verdict': verdict}}, open(f'{{RUN_DIR}}/readout.json', 'w'), indent=1)
""")
    out = [head, setup, paths, config, run_cell, readout]
    if cont:
        out.append(code(r"""
# --- 6. the needle at 512 and 1,024 tokens, on the new base and on base450m_cont (its 1,024 read is logged) ---
for name, ck in (('base_hw_cont', f'{RUN_DIR}/base_hw_cont_final.pt'),
                 ('base450m_cont', f'{DRIVE}/runs/base450m_cont/base450m_cont_final.pt')):
    out = f'{RUN_DIR}/needle_{name}.json'
    if os.path.exists(out):
        print(name, 'needle done'); continue
    env = dict(os.environ, CB_CKPT=ck, CB_CORPUS=CACHE, CUBBY_SPM=TOKENIZER, CB_LENGTHS='512,1024', CB_OUT=out)
    subprocess.run([sys.executable, '-u', 'validation/exp_needle_recall.py'], cwd=REPO, env=env, check=True)
# BLiMP and bits a byte are read with order 0100's scorer once it is on master (Code A's order, in progress).
"""))
    return out


for kind, r in RUNS.items():
    nb = {"cells": cells(kind, r),
          "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "machine_shape": "hm", "gpuType": "A100"},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 5}
    (HERE / r["out"]).write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", r["out"])
