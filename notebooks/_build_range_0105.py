"""Generate range_0105.ipynb: order 0105, step 2 -- where the talk seat's range is lost. Four drafts a turn at 0.7 for
each version of the seat (the base with no adapter, talk_v3a, Q, H, A, A2) on each frozen prompt shape (``today``,
``rows``, ``rows_bare``) of the 150 development turns: 18 runs, 10,800 drafts. It writes the drafts and nothing else;
``validation/range_0105.py`` counts them at home. Re-run after editing:
    python notebooks/_build_range_0105.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "range_0105.ipynb"


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0105: the talk seat's range (step 2, the drafts)

**Why.** The curve's arms say a few things far more often than their rows do. Does the narrowing come from training
(talk_v3a's, or the curve's) or is the base narrow too? Each version drafts on the same frozen prompts, so the
history in a prompt is talk_v3a's (`today`) or A's (`rows`, `rows_bare`).

**What this draws.** For each version and each shape, four drafts a turn as the served chat draws them
(`validation/range_draft_0105.py`: temperature 0.7, top-k 40, `talk_cap`'s cap and cut back, a seed fixed by the
turn). Nothing trains; nothing is measured here.

**Resumable by run:** a finished run has its `.done` file and is skipped; a run in progress resumes at its next turn.

**Upload first** (Code B's list in the inbox): Code A's three files `chat_0104_pools/contexts_0105_{today,rows,rows_bare}.jsonl`, as they are, to `cubbyllm/talk/range_0105/`.
"""),
    code(r"""
# --- setup: clone, deps, Drive ---
import os, sys, subprocess, time, json
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers safetensors numpy "protobuf>=7.35.1"
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
!nvidia-smi --query-gpu=name,memory.total --format=csv
"""),
    code(r"""
# --- paths, and every file checked before anything draws ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CKPT      = f'{DRIVE}/runs/base450m_cont/base450m_cont_final.pt'
TOKENIZER = f'{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json'
CURVE     = f'{DRIVE}/talk/curve_0079'
RANGE     = f'{DRIVE}/talk/range_0105'
DRAFTS    = f'{RANGE}/drafts'
VERSIONS = [('base', 'none'), ('talk_v3a', f'{DRIVE}/talk/talk_v3a'),
            ('talk_curve_Q', f'{CURVE}/talk_curve_Q'), ('talk_curve_H', f'{CURVE}/talk_curve_H'),
            ('talk_curve_A', f'{CURVE}/talk_curve_A'), ('talk_curve_A2', f'{CURVE}/talk_curve_A2')]
SHAPES = ['rows', 'rows_bare', 'today']
need = [CKPT, TOKENIZER] + [f'{RANGE}/contexts_0105_{s}.jsonl' for s in SHAPES]
need += [f'{d}/talk_lora.safetensors' for _, d in VERSIONS if d != 'none']
for p in need:
    assert os.path.exists(p), p
for s in SHAPES:
    rows = [json.loads(l) for l in open(f'{RANGE}/contexts_0105_{s}.jsonl')]
    assert len(rows) == 150 and {r['shape'] for r in rows} == {s}, (s, len(rows))
    print(s, len(rows), 'turns')
os.makedirs(DRAFTS, exist_ok=True)

def stream(cmd, log):
    with open(log, 'a', encoding='utf-8', buffering=1) as f:
        f.write(f"\n=== {time.strftime('%F %T')} {' '.join(cmd[2:])}\n")
        p = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:
            print(line, end=''); f.write(line)
        p.wait()
    assert p.returncode == 0, f'exit {p.returncode}'
"""),
    code(r"""
# --- the 18 runs: each version on each shape ---
took = {}
for name, adapter in VERSIONS:
    for shape in SHAPES:
        run = f'{name}_{shape}'
        out = f'{DRAFTS}/{run}.jsonl'
        if os.path.exists(f'{DRAFTS}/{run}.done'):
            took[run] = json.load(open(f'{DRAFTS}/{run}.done')).get('minutes')
            continue
        t0 = time.time()
        stream([sys.executable, '-u', 'validation/range_draft_0105.py', '--ckpt', CKPT, '--tokenizer', TOKENIZER,
                '--adapter', adapter, '--contexts', f'{RANGE}/contexts_0105_{shape}.jsonl', '--out', out],
               f'{DRAFTS}/draw.log')
        n = sum(1 for _ in open(out))
        assert n == 150, (run, n)
        took[run] = round((time.time() - t0) / 60, 1)
        open(f'{DRAFTS}/{run}.done', 'w').write(json.dumps({'done': time.strftime('%F %T'), 'minutes': took[run]}))
        print(f'== {run}: {n} turns in {took[run]} min')
print('minutes per run:', took)
print('Done: tell Code B the drafts are in', DRAFTS)
"""),
]

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
