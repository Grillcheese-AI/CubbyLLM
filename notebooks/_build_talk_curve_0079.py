"""Generate talk_curve_0079.ipynb: order 0079's learning curve (Cowork, 2026-12-04, on Nick's "go") -- talk_v3a
continued on arms Q, H and A of the drafted conversations, and A again with another seed (A2), one after the other;
after each, the held loss by family at the start and the end, the emotion read's gate on its held test (strict parse,
the prompt in the second shape), and the board's three turns of 2026-11-27 printed for Nick. Re-run after editing:
    python notebooks/_build_talk_curve_0079.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "talk_curve_0079.ipynb"


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0079: the learning curve of Cubby's voice (Q, H, A, A2)

**Why.** Does the voice still improve from half of the drafted conversations to all of them? If not, 1,000
conversations are enough for the go-live set; if it still climbs, more are drafted.

**What this trains.** talk_v3a continued (`--init-adapter`), one pass each, batch 16, lr 2e-4, warmup 50, length
limit 2,048 tokens, on `talk/curve_0079/curve_{Q,H,A}.jsonl` (`validation/sft/curve_0079.py`): the arm's drafted
rows (Q 226 conversations x4, H 452 x2, A 906 x1) plus the same in every arm: Nick's rows x3, the emotion read's
38,134 rows, talk_v3a's own rows (40,000 drawn, its `chat` and `story_open` then left out: 35,777); all in the
second shape. A2 is A with seed 1.

**Resumable by arm:** a finished arm has `DONE` and is skipped. The trainer does not resume inside an arm: after a
disconnect, the arm in progress starts again (about 22 minutes).

**Not for shipping:** Claude wrote the drafted rows; every adapter here gets a `NOT_FOR_SHIPPING` note.
"""),
    code(r"""
# --- setup: clone, deps, Drive ---
import os, sys, subprocess, time, json
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install tokenizers safetensors numpy pandas pyarrow "protobuf>=7.35.1"
from google.colab import drive; drive.mount('/content/drive')
REPO = '/content/CubbyLLM'
!nvidia-smi --query-gpu=name,memory.total --format=csv
"""),
    code(r"""
# --- paths, and every file checked before anything trains ---
DRIVE     = '/content/drive/MyDrive/cubbyllm'
CKPT      = f'{DRIVE}/runs/base450m_cont/base450m_cont_final.pt'
TOKENIZER = f'{DRIVE}/token_cache_base/tokenizer/grillcheese_bbpe128k.json'
INIT      = f'{DRIVE}/talk/talk_v3a'
CURVE     = f'{DRIVE}/talk/curve_0079'
HELD_READ = f'{DRIVE}/talk/emotion_0079/emotion_read_0079_held.jsonl'
ARMS = [('Q', 'curve_Q.jsonl', 0), ('H', 'curve_H.jsonl', 0), ('A', 'curve_A.jsonl', 0), ('A2', 'curve_A.jsonl', 1)]
need = [CKPT, TOKENIZER, f'{INIT}/talk_lora.safetensors', HELD_READ]
need += [f'{CURVE}/{f}' for f in sorted({f for _, f, _ in ARMS})] + [f'{CURVE}/{f}.manifest.json' for f in sorted({f for _, f, _ in ARMS})]
for p in need:
    assert os.path.exists(p), p
for _, f, _ in ARMS[:3]:
    m = json.load(open(f'{CURVE}/{f}.manifest.json'))
    a = m['arms'][m['arm']]
    assert os.path.getsize(f'{CURVE}/{f}') == a['bytes'], f'{f}: not the file the manifest describes'
    print(m['arm'], a['conversations'], 'conversations,', a['drafted_lines'], 'drafted lines,', a['train_rows'], 'train rows')
NOTE = ("NOT FOR SHIPPING: trained on conversations drafted by Claude (order 0079's learning curve). "
        "An experiment only; no adapter trained on these rows serves Cubby.\n")

def stream(cmd, log, env=None):
    with open(log, 'a', encoding='utf-8', buffering=1) as f:
        f.write(f"\n=== {time.strftime('%F %T')} {' '.join(cmd[2:])}\n")
        p = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                             env={**os.environ, **(env or {})})
        for line in p.stdout:
            print(line, end=''); f.write(line)
        p.wait()
    assert p.returncode == 0, f'exit {p.returncode}'
"""),
    code(r"""
# --- train each arm, then its reads ---
F2 = {'CB_TALK_FORMAT': '2'}
took = {}
for arm, data, seed in ARMS:
    OUT = f'{CURVE}/talk_curve_{arm}'
    os.makedirs(OUT, exist_ok=True)
    tag = f'_curve_0079_{arm}'
    if not os.path.exists(f'{OUT}/DONE'):
        t0 = time.time()
        stream([sys.executable, '-u', 'validation/train_talk_torch.py', '--ckpt', CKPT, '--tokenizer', TOKENIZER,
                '--data', f'{CURVE}/{data}', '--init-adapter', INIT, '--by-family', '--epochs', '1', '--batch', '16',
                '--lr', '2e-4', '--warmup', '50', '--max-len', '2048', '--micro-tokens', '16384',
                '--eval-every', '500', '--eval-n', '1000', '--seed', str(seed), '--out', OUT, '--tag', tag],
               f'{OUT}/train.log')
        !cp {REPO}/validation/logs/train_talk_torch{tag}.jsonl {OUT}/
        open(f'{OUT}/NOT_FOR_SHIPPING.txt', 'w').write(NOTE)
        took[arm] = round((time.time() - t0) / 60, 1)
        open(f'{OUT}/DONE', 'w').write(json.dumps({'done': time.strftime('%F %T'), 'minutes': took[arm]}))
    else:
        took[arm] = json.load(open(f'{OUT}/DONE')).get('minutes')
    print(f'== {arm}: trained in {took[arm]} min')
    fam = [json.loads(l) for l in open(f'{OUT}/train_talk_torch{tag}.jsonl') if 'held_loss_by_family' in l]
    for f in sorted(fam[-1]['held_loss_by_family']):
        print(f'   {f:24s} start {fam[0]["held_loss_by_family"][f]:.4f}  end {fam[-1]["held_loss_by_family"][f]:.4f}')
    if not os.path.exists(f'{OUT}/read_held.json'):
        stream([sys.executable, '-u', 'validation/exp_0079_appraiser_read.py', '--torch-ckpt', CKPT, '--cubby', OUT,
                '--tokenizer', TOKENIZER, '--held', HELD_READ, '--tag', f'{tag}_held'], f'{OUT}/read.log', F2)
        !cp {REPO}/validation/logs/exp_0079_appraiser_read{tag}_held.json {OUT}/read_held.json
    r = json.load(open(f'{OUT}/read_held.json'))['held']
    print('   the emotion read (strict):', {s: v.get('right_strict_share', v) if isinstance(v, dict) else v for s, v in r.items()})
    if not os.path.exists(f'{OUT}/board.json'):
        stream([sys.executable, '-u', 'validation/curve_board_0079.py', '--ckpt', CKPT, '--adapter', OUT,
                '--tokenizer', TOKENIZER, '--out', f'{OUT}/board.json'], f'{OUT}/board.log', F2)
    for t in json.load(open(f'{OUT}/board.json')):
        print(f"   User: {t['user']}\n   Cubby: {t['reply']}")
print('minutes per arm:', took)
"""),
]

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
