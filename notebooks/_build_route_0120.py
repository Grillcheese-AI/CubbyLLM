"""Generate route_0120.ipynb: order 0120's route seat on Colab -- a fresh LoRA role on the 450M (the emitter's layout,
rank 16 / alpha 32) trained on the rule-labelled route rows, then the seat's route read on the held sets. The notebook
is thin; the logic is validation/train_emitter_torch.py and validation/route_read_torch_0120.py. Re-run after editing:
    python notebooks/_build_route_0120.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "route_0120.ipynb"


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0120: the route seat (think mode) -- the 450M proposes where a request goes

**What this trains.** A new LoRA role on base450m (`base450m_cont_final.pt`), the program emitter's layout (rank 16,
alpha 32, every projection), from zero, one epoch, batch 16, lr 2e-4, 384 tokens. The rows: `route_0120/emitter_route_0120.jsonl`
(`validation/builders/route_rows_0120.py`), rule-labelled, no model wrote them. The prompt is the emitter's own
(`Question:` / `Program:`), and the target is the route program:
`bind frame, ROUTE1, "facts";` (a word problem: plans then math; a calculation: math then plans).

| item | train rows | held |
|---|---|---|
| facts | 6,000 (gen 3, WebQuestions, NQ) | 300 |
| plans | 6,000 (GSM8K train, without the 329 dev) | 329 |
| math | 4,185 (0119's generator) | 300 |
| talk | 6,000 (Topical-Chat) | 300 |
| memory | 3,000 (templates) | 300 |

**The read here** (the seat alone, `validation/route_read_torch_0120.py`): on each held set, the share whose first
proposed item is the set's item. The thalamus's arm and the end-to-end line (right, spoken wrong, added time; arms
T / P / P+R) run on the local card through the harness, with this adapter (Code B, `validation/exp_0120_read.py`).

**Before running:** agent-b merged into master (the notebook clones master), and the `route_0120` folder copied to
`MyDrive/cubbyllm/emitter/route_0120/`. **Run it only at Nick's word on units.** An A100 is plenty; disconnect when
the last cell prints.
"""),
    code(r"""
# --- setup: clone, deps, Drive (once per session) ---
import os, sys, subprocess, time, json, math
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers safetensors numpy psutil
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
assert os.path.exists(f'{REPO}/validation/route_read_torch_0120.py'), 'agent-b is not merged into master yet'
!nvidia-smi --query-gpu=name,memory.total --format=csv
"""),
    code(r"""
# --- the run ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CKPT      = f'{DRIVE}/runs/base450m_cont/base450m_cont_final.pt'
TOKENIZER = f'{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json'
ROWS_DIR  = f'{DRIVE}/emitter/route_0120'
DATA      = f'{ROWS_DIR}/emitter_route_0120.jsonl'                  # train + a 1/64 val split of the train rows
OUT       = f'{DRIVE}/emitter/cubby450m_route_0120'
EPOCHS, BATCH, LR, RANK, ALPHA, SEED, MAX_LEN = 1, 16, 2e-4, 16, 32, 0, 384
for p in (CKPT, TOKENIZER, DATA, *(f'{ROWS_DIR}/held_{i}.jsonl' for i in ('facts', 'plans', 'math', 'talk', 'memory'))):
    assert os.path.exists(p), p
ROWS = sum(1 for line in open(DATA, encoding='utf-8') if json.loads(line)['split'] == 'train')
STEPS = math.ceil(EPOCHS * ROWS / BATCH)
print(ROWS, 'train rows ->', STEPS, 'steps')
"""),
    code(r"""
# --- train (one session; the val split is generated at the end: text_exact per item) ---
if os.path.exists(f'{OUT}/emitter_lora.safetensors') and os.path.exists(f'{OUT}/TRAINED'):
    print('done already ->', OUT)
else:
    os.makedirs(OUT, exist_ok=True)
    tag = '_route_0120'
    cmd = [sys.executable, '-u', 'validation/train_emitter_torch.py', '--ckpt', CKPT, '--tokenizer', TOKENIZER,
           '--data', DATA, '--out', OUT, '--steps', str(STEPS), '--batch', str(BATCH), '--lr', str(LR),
           '--rank', str(RANK), '--alpha', str(ALPHA), '--max-len', str(MAX_LEN), '--seed', str(SEED),
           '--gen-per-task', '64', '--gen-max-new', '96', '--gen-batch', '32', '--tag', tag]
    with open(f'{OUT}/train.log', 'a', encoding='utf-8', buffering=1) as f:
        f.write(f"\n=== {time.strftime('%F %T')} {' '.join(cmd[2:])}\n")
        p = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:
            print(line, end=''); f.write(line)
        p.wait()
    os.system(f'cp {REPO}/validation/logs/train_emitter_torch{tag}.* {OUT}/ 2>/dev/null')
    if p.returncode == 0:
        open(f'{OUT}/TRAINED', 'w').write(time.strftime('%F %T'))
    print('exit', p.returncode, '->', OUT)
"""),
    code(r"""
# --- the seat's route read on the held sets (never trained on) ---
DAY = time.strftime('%Y-%m-%d')
LOG = f'{OUT}/route_read_torch_0120_{DAY}.json'
!cd {REPO} && python validation/route_read_torch_0120.py --ckpt {CKPT} --adapter {OUT} --tokenizer {TOKENIZER} --held-dir {ROWS_DIR} --out {LOG}
print(json.dumps({k: v for k, v in json.load(open(LOG)).items() if k != 'items'}, indent=1))
"""),
]

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
