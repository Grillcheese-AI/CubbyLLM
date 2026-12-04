"""curve_0079 -- order 0079's learning curve: the arms' training files (the section "The learning curve: the arms, the
notebook and the reads", Cowork, 2026-12-04, on Nick's "go").

    python validation/sft/curve_0079.py --rows <merge --max-words 35 --nick-rows ... output> \
        --emotion <talk_emotion_0079.jsonl> --v3a <talk_v3a.jsonl> --tokenizer <grillcheese_bbpe128k.json> \
        --out <folder> [--manifest validation/logs/curve_0079_<date>.json]

- **The arms**, nested, drawn by conversation, for each language: the train conversations sorted by the SHA-256 of
  ``0079:curve:<conversation id>`` (the row's id without ``chat-`` and the turn's number); Q the first quarter, H the
  first half, A all (floor). Q's drafted rows 4 times, H's twice, A's once (``copy`` 0..n-1).
- **The same in every arm:** Nick's rows as the merge wrote them (3 times); the emotion read's rows without the
  pilot's chat rows; 40,000 of talk_v3a's own rows drawn by seed 79, each family at its share of the train rows
  (largest remainder), then its `chat` and `story_open` rows left out (Cowork's review), all in the second shape (`talk_format2_0079.convert`; a row it cannot read back is left out, counted).
- **The held rows**, the same in every file: the 46 held conversations, the emotion read's held rows, and 8 of
  talk_v3a's held rows per family (seed 79), for the held loss by family. Drafted rows are family ``chat_0079`` and
  Nick's ``chat_0079_nick``, so they are told apart from talk_v3a's own ``chat``.
- **Lengths** (the trainer drops a row longer than ``--max-len`` tokens, prompt + answer + </s>; it never cuts one):
  counted at 320 and 2,048 for every row written.
Every file says NOT_FOR_SHIPPING in its manifest: Claude wrote the drafted rows. The rows stay off the repo; the
manifest holds counts only.

Wired: STANDALONE (a data builder; `notebooks/_build_talk_curve_0079.py` trains on its files).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation" / "sft"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from talk_format2_0079 import convert  # noqa: E402

__wiring__ = "STANDALONE"

ARMS = (("Q", 4, 4), ("H", 2, 2), ("A", 1, 1))      # (arm, share denominator, times shown)
REPLAY, SEED, HELD_PER_FAMILY = 40_000, 79, 8
# Cowork's review of 8ad1d35: talk_v3a's `chat` (another set's long assistant answers under `Cubby:`) and
# `story_open` (story continuations, not grounding) leave the replay after the draw; no redraw, held rows unchanged.
LEFT_OUT = ("chat", "story_open")
LIMITS = (320, 2048)


def read(path) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def conv_id(row: dict) -> str:
    return row["id"][len("chat-"):].rsplit(":", 1)[0]


def draw(rows: list[dict]) -> dict[str, list[str]]:
    """The train conversations of each arm, nested, per language."""
    by = collections.defaultdict(set)
    for r in rows:
        by[r["lang"]].add(conv_id(r))
    key = lambda c: hashlib.sha256(f"0079:curve:{c}".encode()).hexdigest()  # noqa: E731
    out = {a: [] for a, _, _ in ARMS}
    for lang in sorted(by):
        order = sorted(by[lang], key=key)
        for arm, d, _ in ARMS:
            out[arm] += order[:len(order) // d]
    return out


def quotas(counts: dict[str, int], n: int) -> dict[str, int]:
    """n split over the families at their shares, by largest remainder (ties by name)."""
    total = sum(counts.values())
    exact = {f: n * c / total for f, c in counts.items()}
    got = {f: int(x) for f, x in exact.items()}
    for f in sorted(exact, key=lambda f: (-(exact[f] - got[f]), f))[:n - sum(got.values())]:
        got[f] += 1
    return got


def replay(path, n: int = REPLAY, seed: int = SEED, held_per: int = HELD_PER_FAMILY, left_out=LEFT_OUT):
    """talk_v3a's rows in the second shape: n train rows drawn at the families' shares, `left_out` families then
    dropped (the rest stays as drawn), `held_per` held rows a family (every family, the left-out ones too).
    talk_v3a's training kept all 254,231 of its train rows (--max-len 1024), so every converted one may be drawn."""
    train, held, left = collections.defaultdict(list), collections.defaultdict(list), collections.Counter()
    for r in read(path):
        c = convert(r)
        if c is None:
            left[r["family"]] += 1
            continue
        (train if r["split"] == "train" else held)[r["family"]].append(c)
    q = quotas({f: len(v) for f, v in train.items()}, n)
    rng = random.Random(seed)
    drawn = [dict(r, source_mix="talk_v3a replay") for f in sorted(q) for r in rng.sample(train[f], q[f])]
    got = [r for r in drawn if r["family"] not in left_out]     # drawn first, so the rest is as it was drawn
    hrng = random.Random(seed + 1)
    hold = [dict(r, source_mix="talk_v3a replay") for f in sorted(held)
            for r in hrng.sample(held[f], min(held_per, len(held[f])))]
    return got, hold, {"by_family": {f: k for f, k in q.items() if f not in left_out},
                       "left_out_after_draw": {f: q.get(f, 0) for f in left_out},
                       "held_by_family": {f: min(held_per, len(v)) for f, v in sorted(held.items())},
                       "left_out_unreadable": dict(left), "train_converted": sum(map(len, train.values()))}


def emotion(path):
    """The emotion read's rows in the second shape, without the pilot's chat rows."""
    rows = [r for r in read(path) if r.get("source") != "chat_0079_pilot"]
    out = [convert(r) for r in rows]
    assert all(out), "an emotion row could not be read back"
    return [r for r in out if r["split"] == "train"], [r for r in out if r["split"] == "held"]


def lengths(rows: list[dict], tokenizer: str) -> dict:
    """Tokens of prompt + ' ' + answer + </s>, as `talk_data.encode_records` counts them; over each limit by family."""
    from tokenizers import Tokenizer
    tk = Tokenizer.from_file(tokenizer)
    ps = tk.encode_batch([r["prompt"] for r in rows])
    ts = tk.encode_batch([" " + r["answer"] for r in rows])
    n = [len(p.ids) + len(t.ids) + 1 for p, t in zip(ps, ts)]
    over = {lim: collections.Counter(r["family"] for r, k in zip(rows, n) if k > lim) for lim in LIMITS}
    return {"tokens": n, "over": {str(lim): dict(c.most_common()) for lim, c in over.items()},
            "longest": max(n), "total": sum(n)}


def build(a) -> dict:
    merged = read(a.rows)
    drafted = [dict(r, family="chat_0079") for r in merged if r["id"].startswith("chat-")]
    nick = [dict(r, family="chat_0079_nick") for r in merged if not r["id"].startswith("chat-")]
    train = [r for r in drafted if r["split"] == "train"]
    held_chat = [r for r in drafted if r["split"] == "held"]
    assert all(r["split"] == "train" for r in nick)
    arms = draw(train)
    emo_train, emo_held = emotion(a.emotion)
    rep, rep_held, rep_info = replay(a.v3a)
    held = held_chat + emo_held + rep_held
    shared = nick + emo_train + rep
    toks = lengths(train + shared + held, a.tokenizer)
    size = dict(zip((r["id"] for r in train + shared + held), toks["tokens"]))
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    m = {"what": __doc__.split("\n\n")[0], "not_for_shipping": "drafted rows are Claude's output: no adapter trained "
         "on them ships", "rows_from": pathlib.Path(a.rows).name, "seed": SEED, "arms": {},
         "shared": {"nick_lines": len(nick), "emotion_train": len(emo_train), "replay": len(rep), "replay_info": rep_info},
         "held": {"chat_0079": len(held_chat), "chat_0079_conversations": len({conv_id(r) for r in held_chat}),
                  "emotion_read": len(emo_held), "talk_v3a replay": len(rep_held)},
         "over_limit_rows": toks["over"], "longest_tokens": toks["longest"]}
    for arm, _, times in ARMS:
        keep = set(arms[arm])
        mine = [r for r in train if conv_id(r) in keep]
        rows = [dict(r, copy=j, id=f"{r['id']}#c{j}") for r in mine for j in range(times)] + shared + held
        path = out / f"curve_{arm}.jsonl"
        with open(path, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        tr_tok = sum(size[r["id"].split("#c")[0]] for r in mine) * times + sum(size[r["id"]] for r in shared)
        m["arms"][arm] = {"conversations": len(keep), "drafted_rows": len(mine), "times": times,
                          "drafted_lines": len(mine) * times,
                          "by_lang": dict(collections.Counter(r["lang"] for r in mine)),
                          "train_rows": len(mine) * times + len(shared), "held_rows": len(held),
                          "train_tokens": tr_tok, "file": path.name, "bytes": path.stat().st_size}
        (out / f"curve_{arm}.jsonl.manifest.json").write_text(json.dumps({**m, "arm": arm}, indent=1,
                                                                         ensure_ascii=False) + "\n", encoding="utf-8")
    if a.manifest:
        pathlib.Path(a.manifest).write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("--rows", "--emotion", "--v3a", "--tokenizer", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--manifest", default="")
    m = build(ap.parse_args(argv))
    print(json.dumps({k: m[k] for k in ("arms", "shared", "held", "over_limit_rows", "longest_tokens")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
