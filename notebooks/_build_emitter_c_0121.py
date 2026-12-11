"""Generate emitter_c_0121.ipynb: order 0121's arm C on Colab -- S1's recipe on the constraint rows (one document a
problem: the question with its slots, then the unknowns, one equation a line, the unknown asked), then its read on
GSM8K dev (329) and the program-first 236 with the real VM, Z3 in 0119's sandboxed worker. The notebook is thin; the
logic is validation/train_emitter_torch.py and validation/exp_0121_read.py. Re-run after editing:
    python notebooks/_build_emitter_c_0121.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "emitter_c_0121.ipynb"
CUBELANG_COMMIT = "efa2559"      # the build 0078's Colab reads used (the decimal-compare fix)


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0121, arm C: the 450M states a word problem as constraints; Z3 solves; the VM certifies

**What this trains.** S1's recipe (`cubby450m_s1_0078`: from the Gate A adapter, one epoch, batch 16, lr 2e-4, rank 16 /
alpha 32, 1,024 tokens, `--no-gen`) on `constraints_0121.jsonl`: TinyGSM part 0's kept programs converted by rule
(`validation/builders/constraints_0121.py`), every row solved by 0119's Z3 helper and certified by the VM, the eval
questions out. Its counts: `validation/logs/constraints_0121_2026-12-11.json`.

**The read** (the order's acceptance; `validation/exp_0121_read.py`): k = 8 sampled sets a question (temperature 0.7,
top-k 40), each filled by the host, solved by Z3, certified by the VM; spoken at m = 7 of 8. **Gate:** at least 37 right
and 0 wrong on dev 80:200 (S1: 32, 0). **Kill:** fewer than 32 right, or any wrong. Reported: the 209 split and the
program-first 236.

**Run it only at Nick's word on units.** Disconnect when the last cell prints its summary.
"""),
    code(r"""
# --- setup: clone, deps, Drive (once per session) ---
import os, sys, subprocess, time, json, math
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers safetensors numpy sympy z3-solver psutil "protobuf>=7.35.1"
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
!nvidia-smi --query-gpu=name,memory.total --format=csv
"""),
    code(r"""
# --- the VM: cubelang at the commit 0078's Colab reads used ---
COMMIT = '__COMMIT__'
if not os.path.exists('/content/cubelang/target/release/cubelang'):
    !curl -sSf https://sh.rustup.rs | sh -s -- -y -q > /dev/null
    !git clone -q https://github.com/Grillcheese-AI/cubelang.git /content/cubelang
    !cd /content/cubelang && git checkout -q {COMMIT} && $HOME/.cargo/bin/cargo build --release -q
EXE = '/content/cubelang/target/release/cubelang'
os.environ['CUBELANG_EXE'] = EXE
print(subprocess.run([EXE, 'check', '/content/cubelang/examples/gsm8k.cube'], capture_output=True, text=True).stdout.strip())
""".replace("__COMMIT__", CUBELANG_COMMIT)),
    code(r"""
# --- the run (S1's settings; only the data differs) ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CKPT      = f'{DRIVE}/runs/base450m_cont/base450m_cont_final.pt'
TOKENIZER = f'{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json'
C_DATA    = f'{DRIVE}/emitter/constraints_0121.jsonl'           # train + a 1/256 val split (trains on train)
C_FROM    = f'{DRIVE}/emitter/cubby450m_v12e_w_tg_cont'             # the Gate A adapter, as S1 started from
OUT       = f'{DRIVE}/emitter/cubby450m_c_0121'
DEV       = f'{DRIVE}/emitter/emitter_sft_v12e_w_slots.jsonl'        # GSM8K dev = its 329 val arithmetic records
PF        = f'{DRIVE}/emitter/pf_heldout_eval_w_slots.jsonl'         # the program-first 236
EPOCHS, BATCH, LR, RANK, ALPHA, SEED, MAX_LEN = 1, 16, 2e-4, 16, 32, 0, 1024
for p in (CKPT, TOKENIZER, C_DATA, DEV, PF, f'{C_FROM}/emitter_lora.safetensors'):
    assert os.path.exists(p), p
ROWS = sum(1 for line in open(C_DATA, encoding='utf-8') if json.loads(line)['split'] == 'train')
STEPS = math.ceil(EPOCHS * ROWS / BATCH)
print('C', ROWS, 'train rows ->', STEPS, 'steps')
"""),
    code(r"""
# --- train (one session: the trainer saves every 500 steps but does not resume at a step) ---
if os.path.exists(f'{OUT}/emitter_lora.safetensors') and os.path.exists(f'{OUT}/TRAINED'):
    print('done already ->', OUT)
else:
    os.makedirs(OUT, exist_ok=True)
    tag = '_c_0121'
    cmd = [sys.executable, '-u', 'validation/train_emitter_torch.py', '--ckpt', CKPT, '--tokenizer', TOKENIZER,
           '--data', C_DATA, '--out', OUT, '--steps', str(STEPS), '--batch', str(BATCH), '--lr', str(LR),
           '--rank', str(RANK), '--alpha', str(ALPHA), '--max-len', str(MAX_LEN), '--seed', str(SEED),
           '--resume-adapter', C_FROM, '--tag', tag, '--no-gen']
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
# --- the read: dev (329) and the program-first 236, resumable (a question already in its rows file is skipped) ---
DAY = time.strftime('%Y-%m-%d')
for name, data in (('dev', DEV), ('pf', PF)):
    rows = f'{OUT}/read_{name}_c_0121.jsonl'
    cmd = [sys.executable, '-u', 'validation/exp_0121_read.py', '--arm', 'c', '--ckpt', CKPT, '--adapter', OUT,
           '--tokenizer', TOKENIZER, '--data', data, '--out', rows]
    p = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in p.stdout:
        print(line, end='')
    p.wait()
    print(name, 'exit', p.returncode)
"""),
    code(r"""
# --- the acceptance: dev 80:200 at k 8, m 7 (the gate and the kill), the 209, the 236 ---
summary = f'{OUT}/read_summary_c_0121.json'
!cd {REPO} && python validation/exp_0121_read.py --score {OUT}/read_dev_c_0121.jsonl --pf {OUT}/read_pf_c_0121.jsonl --log {summary}
"""),
]

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
