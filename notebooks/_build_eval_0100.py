"""Generate eval_0100.ipynb: order 0100 on Colab -- CroissantLLM and LFM2.5-2.6B read every set (the scorer of the
CPU arms, `validation/exp_0100_run.py`, on the card in float32) and write the generation check's replies
(`validation/exp_0100_gen.py`). Both are past six hours each on the home CPU, so they run here (Nick's run; the
order allows it). Nothing is written to Drive: the sets come in as one zip (`validation/exp_0100_pack.py`, uploaded
in the notebook), the rows go out as one zip (downloaded at the end). Re-run after editing:
    python notebooks/_build_eval_0100.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
OUT = HERE / "eval_0100.ipynb"


def _src(text):
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]] if lines else []


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": _src(text)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": _src(text)}


CELLS = [
    md(r"""
# Order 0100 on Colab: CroissantLLM and LFM2.5-2.6B

**What this runs.** The two models too slow for the home CPU read every set of order 0100 with the same scorer as the
CPU arms (`validation/exp_0100_run.py`: each text after the model's start token, its log-probabilities summed, in
float32 with TF32 off), then write the generation check's replies (`validation/exp_0100_gen.py`: 100 Wikipedia
articles a language, 128 new tokens, greedy and sampled). The language of each reply is labelled at home.

**Before you start:** have `sets_0100.zip` at hand (Code A packs it at home with `validation/exp_0100_pack.py`; it
is not in the repo). The first code cell asks for it.

**Nothing is written to Drive.** At the end the rows download as `rows_0100_colab.zip`. Keep the tab open until the
download starts and it prints `0100 colab done`. If Colab disconnects, run it again from the top: a set whose rows
exist is skipped.

A100 or L4 both work (about 30 to 60 minutes in all on an A100).
"""),
    code(r"""
# --- setup: clone, deps, the sets (uploaded) ---
import os, sys, subprocess, json, time, hashlib, zipfile
if not os.path.exists('/content/CubbyLLM'):
    !git clone -q https://github.com/Grillcheese-AI/CubbyLLM.git /content/CubbyLLM
else:
    !cd /content/CubbyLLM && git pull -q --ff-only
!pip -q install "transformers==5.5.1" pyarrow safetensors
REPO, DS = '/content/CubbyLLM', '/content/datasets'
if not os.path.exists(f'{DS}/MANIFEST_0100_colab.json'):
    from google.colab import files
    up = files.upload()                                   # pick sets_0100.zip
    zipfile.ZipFile(next(iter(up)), 'r').extractall(DS)
man = json.load(open(f'{DS}/MANIFEST_0100_colab.json'))
for rel, m in man.items():                                # the very bytes the CPU arms read
    h = hashlib.sha256(open(f'{DS}/{rel}', 'rb').read()).hexdigest()
    assert h == m['sha256'], f'{rel}: not the file packed at home'
os.environ['CUBBY_DATASETS'] = DS
CARD = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip()
print('card:', CARD, '| sets:', len(man), 'files, checked')
"""),
    code(r"""
# --- the models, by the commits the order fixed ---
os.environ['HF_HUB_CACHE'] = '/content/hf'
from huggingface_hub import snapshot_download
MODELS = [('croissantllm/CroissantLLMBase', '47baabdf7ed66de1d33e159e62a5aa947c7e2553', 'croissant'),
          ('LiquidAI/LFM2.5-2.6B', '7141b56cd4650af95c7c7b86983443aed050c96a', 'lfm25_26b')]
for repo, commit, _ in MODELS:
    print(repo, '->', snapshot_download(repo, revision=commit))
SETS = ['blimp', 'qfrblimp', 'multiblimp_fr', 'xnli_en', 'xnli_fr', 'wiki_en', 'wiki_fr', 'book']
def run(args, log):
    with open(log, 'a', encoding='utf-8', buffering=1) as f:
        f.write(f"\n=== {time.strftime('%F %T')} {CARD} {' '.join(args)}\n")
        p = subprocess.Popen([sys.executable, '-u'] + args, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, bufsize=1, env=dict(os.environ, HF_HUB_OFFLINE='1'))
        for line in p.stdout:
            if 'Warn' not in line:
                print(line, end=''); f.write(line)
        p.wait()
    assert p.returncode == 0, f'exit {p.returncode}'
"""),
    code(r"""
# --- every set, then the generation check, a model at a time ---
LOGS = f'{REPO}/validation/logs'
for repo, commit, label in MODELS:
    for s in SETS:
        if os.path.exists(f'{LOGS}/_exp_0100_{s}_{label}.rows.jsonl'):
            print('done already:', s, label); continue
        extra = ['--items', f'{DS}/book/items.jsonl'] if s == 'book' else []
        run(['validation/exp_0100_run.py', '--set', s, '--arm', 'hf', '--repo', repo, '--revision', commit,
             '--label', label, '--device', 'cuda', '--budget', '4096'] + extra, f'{LOGS}/_colab_0100.log')
    if not os.path.exists(f'{LOGS}/_exp_0100_gen_{label}.jsonl'):
        run(['validation/exp_0100_gen.py', '--arm', 'hf', '--repo', repo, '--revision', commit, '--label', label,
             '--device', 'cuda'], f'{LOGS}/_colab_0100.log')
"""),
    code(r"""
# --- home: the rows, zipped and downloaded ---
import glob
from google.colab import files
out = '/content/rows_0100_colab.zip'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(glob.glob(f'{LOGS}/_exp_0100_*_croissant*') + glob.glob(f'{LOGS}/_exp_0100_*_lfm25_26b*')
                    + [f'{LOGS}/_colab_0100.log']):
        z.write(p, os.path.basename(p))
print(sorted(zipfile.ZipFile(out).namelist()), round(os.path.getsize(out) / 1e6, 1), 'MB')
files.download(out)
print('0100 colab done ->', out)
"""),
]

nb = {"cells": CELLS, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100"},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 0}
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", OUT)
