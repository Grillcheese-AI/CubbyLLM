"""Generate emitter_entity_0101.ipynb: order 0101's step 8 on Colab -- S0's programs adapter trained again, with S0's
own recipe, on 0109's entity base (`more_A_slotb.pt`), and that base exported for grilly2. Only the base differs
from S0. The read is 0101's, at home. Re-run after editing:
    python notebooks/_build_emitter_entity_0101.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "emitter_entity_0101.ipynb"


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0101, step 8: the programs adapter on the entity base

**What this trains.** S0 (`cubby450m_v12e_w_step_cont`, the programs adapter Cubby serves) is the Gate A adapter
(`cubby450m_v12e_w_tg_cont`) continued one epoch on `emitter_sft_v12e_w_tg30_step.jsonl`: 4,691 steps of 32, lr 2e-4,
rank 16 / alpha 32, up to 1,024 tokens, seed 0, on `base450m_cont_final.pt`. **This run is the same start, the same
data and the same recipe on 0109's entity base** (`runs/more_A/more_A_slotb.pt`, step 9,071). Only the base differs.
S0 took 34.6 min on an A100.

**It also exports the entity base** for grilly2 (`validation/export_base.py`), so 0101's read at home can load it.

**Running it from another Google account.** The notebook reads and writes `MyDrive/cubbyllm`. From the account that
owns the files, share the `cubbyllm` folder with the other account as an editor; in the other account, open
"Shared with me", right-click `cubbyllm`, "Organize", "Add shortcut", and put it in My Drive. Nothing else changes.

**It resumes:** a finished step is skipped when its files exist. Disconnect when it prints `0101 step 8 done`.
"""),
    code(r"""
# --- setup: clone, deps, Drive ---
import os, sys, subprocess, time, json, math, hashlib
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers safetensors numpy "protobuf>=7.35.1"
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
CARD = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip()
print('card:', CARD)
"""),
    code(r"""
# --- paths and S0's recipe ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
BASE      = f'{DRIVE}/runs/more_A/more_A_slotb.pt'                    # 0109's entity base, step 9,071
TOKENIZER = f'{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json'
DATA      = f'{DRIVE}/emitter/emitter_sft_v12e_w_tg30_step.jsonl'       # S0's file
FROM      = f'{DRIVE}/emitter/cubby450m_v12e_w_tg_cont'                 # the Gate A adapter, as S0 started from
ADAPTER   = f'{DRIVE}/emitter/cubby450m_s0_entity'                      # the new adapter; S0 is left as it is
EXPORT    = f'{DRIVE}/runs/more_A/grilly'                               # the entity base for grilly2
EPOCHS, BATCH, LR, RANK, ALPHA, SEED, MAX_LEN = 1, 32, 2e-4, 16, 32, 0, 1024
S0_STEPS  = 4691
import torch
MEM = torch.cuda.get_device_properties(0).total_memory
MICRO = 0 if MEM >= 70e9 else (8192 if MEM >= 39e9 else 4096)          # the L4 needed chunks of 4,096 (0082)
print('micro-batch tokens:', MICRO or 'off (the whole batch at once)')
for p in (BASE, TOKENIZER, DATA, f'{FROM}/emitter_lora.safetensors'):
    assert os.path.exists(p), f'missing: {p}  (is the cubbyllm shortcut in My Drive?)'
ROWS = sum(int(r.get('repeat', 1) or 1) for r in map(json.loads, open(DATA, encoding='utf-8')) if r['split'] == 'train')
STEPS = math.ceil(EPOCHS * ROWS / BATCH)
print(ROWS, 'train rows ->', STEPS, 'steps (S0 ran', S0_STEPS, ')')
assert STEPS == S0_STEPS, 'the data file is not the one S0 read: stop and tell Cowork'
def stream(cmd, log):
    with open(log, 'a', encoding='utf-8', buffering=1) as f:
        f.write(f"\n=== {time.strftime('%F %T')} {CARD} {' '.join(cmd[2:])}\n")
        p = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:
            print(line, end=''); f.write(line)
        p.wait()
    assert p.returncode == 0, f'exit {p.returncode}'
def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 24), b''):
            h.update(block)
    return h.hexdigest()
"""),
    code(r"""
# --- the entity base exported for grilly2 (CPU, a few minutes) ---
if os.path.exists(f'{EXPORT}/model.safetensors'):
    print('exported already ->', EXPORT)
else:
    os.makedirs(EXPORT, exist_ok=True)
    stream([sys.executable, '-u', 'validation/export_base.py', '--ckpt', BASE, '--out', EXPORT, '--tokenizer', TOKENIZER],
           f'{EXPORT}/export.log')
hashes = {'more_A_slotb.pt': sha256(BASE), 'grilly/model.safetensors': sha256(f'{EXPORT}/model.safetensors')}
json.dump(hashes, open(f'{EXPORT}/sha256.json', 'w'), indent=1)
print(hashes)
"""),
    code(r"""
# --- the adapter: S0's start, data and recipe, on the entity base ---
if os.path.exists(f'{ADAPTER}/TRAINED'):
    print('trained already ->', ADAPTER)
else:
    os.makedirs(ADAPTER, exist_ok=True)
    stream([sys.executable, '-u', 'validation/train_emitter_torch.py', '--ckpt', BASE, '--tokenizer', TOKENIZER,
            '--data', DATA, '--out', ADAPTER, '--steps', str(STEPS), '--batch', str(BATCH), '--lr', str(LR),
            '--rank', str(RANK), '--alpha', str(ALPHA), '--max-len', str(MAX_LEN), '--seed', str(SEED),
            '--micro-tokens', str(MICRO), '--resume-adapter', FROM, '--tag', '_0101_s0_entity',
            '--gen-per-task', '16', '--gen-batch', '32'], f'{ADAPTER}/train.log')
    os.system(f'cp {REPO}/validation/logs/train_emitter_torch_0101_s0_entity.* {ADAPTER}/ 2>/dev/null')
    open(f'{ADAPTER}/TRAINED', 'w').write(f"{time.strftime('%F %T')} {CARD}")
print('0101 step 8 done ->', ADAPTER, 'and', EXPORT)
"""),
]

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
