"""validation/count_0177.py -- order 0177's item 0: every talk row committed since 0158 (held reads included), read
from git, and its echoes counted (no read, no card).

- **The reads:** each ``validation/logs/*.jsonl`` of an order 0158 or later in any ``--ref`` (one blob a path), with
  its ``.meta.json`` from the same ref; the chat vaults, histories and boot files are never committed and never read.
  Two row forms: the benches' (``rec`` with ``kind``, ``reply``, ``route``, ``talk_dropped``) and the doors' of 0174 /
  0176 (``kind``, ``said``, ``door``, ``lang``, ``cls``).
- **A talk row:** kind ``chat``. **An echo:** `score_0171.talk_kind`'s echo, short echo or near echo of the turn.
- **The set's row** (language, class, subject) by the read's set hash among ``--sets``; else the row's own fields;
  else the language by `turn_lang.read` (marked).
- **Where an echo is made:** a fixed line (``unsure_lines``) is a fallback; a row whose ``talk_dropped`` is not empty
  spoke after 0171's guard dropped drafts (each dropped draft kept, and whether it echoed too); else the seat's draft.
  The kept drafts before any guard are only those (``offered`` and ``rejected`` are not kept in the reads).
- **By:** language, class, arm, 0171's talk flags (``CB_TALK_WHOLE``, ``CB_TALK_SEED``), 0173's (``CB_FACT_ROUTE``,
  ``CB_TALK_ROUTE``), the turn's place among the read's talk turns (the history holds talk turns only), the turn's
  words, its end mark, the reply's words; and by text: how many reads echo the same turn.

    python validation/count_0177.py --ref <ref> [...] --sets <set.jsonl> [...] --out <json> [--rows 20]

Wired: STANDALONE (validation; reads git and set files only).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import score_0171 as S  # noqa: E402

__wiring__ = "STANDALONE"

ECHOES = ("echo", "short echo", "near echo")
PRIVATE = re.compile(r"vault|history|booted|wiki_rejected|prompts")
ORDER = re.compile(r"^[a-z_]*?(\d{4})")
TALK_FLAGS = ("CB_TALK_WHOLE", "CB_TALK_SEED")
WINDOW = 4                       # cubby_serve/cli.py --chat-history 4: the talk exchanges inline in the prompt
ROUTE_FLAGS = ("CB_FACT_ROUTE", "CB_TALK_ROUTE")


def _git(*args) -> bytes:
    return subprocess.run(["git", *args], capture_output=True, check=True, cwd=ROOT).stdout


def reads(refs: list, since: int = 158) -> dict:
    """{path: (blob, ref, meta blob or None)}: every committed read of an order >= ``since``, one blob a path."""
    blobs: dict = {}
    for r in refs:
        for line in _git("ls-tree", "-r", "--format=%(objectname) %(path)", r, "--", "validation/logs").decode().splitlines():
            b, p = line.split(" ", 1)
            blobs.setdefault(p, (b, r))
    out = {}
    for p, (b, r) in blobs.items():
        name = p.rsplit("/", 1)[-1]
        m = ORDER.match(name)
        if p.endswith(".jsonl") and m and int(m.group(1)) >= since and not PRIVATE.search(name):
            meta = blobs.get(p[:-len(".jsonl")] + ".meta.json")
            out[p] = (b, r, meta[0] if meta else None)
    return out


def set_index(paths: list) -> dict:
    """{sha256 of the file: {row id: row}} for each set file."""
    out = {}
    for p in paths:
        raw = pathlib.Path(p).read_bytes()
        out[hashlib.sha256(raw).hexdigest()] = {r["id"]: r for r in map(json.loads, raw.decode("utf-8").splitlines()) if r}
    return out


def _row(x: dict) -> tuple:
    """(kind, reply, dropped, door) of a row in either form."""
    if isinstance(x.get("rec"), dict):
        rec = x["rec"]
        return rec.get("kind"), rec.get("reply") or "", rec.get("talk_dropped") or [], None
    return x.get("kind"), x.get("said") or "", [], x.get("door")


def flags(meta: dict) -> dict:
    env = {**(meta.get("flags") or {}), **(meta.get("env") or {})}
    return {"0171": "on" if any(env.get(k) == "1" for k in TALK_FLAGS) else "off",
            "0173": "on" if env.get("CB_TALK_ROUTE") == "1" else "0170 only" if env.get("CB_FACT_ROUTE") == "1" else "off"}


def end_mark(text: str) -> str:
    t = (text or "").rstrip()
    return t[-1] if t and t[-1] in "?!." else "none"


def words(text: str) -> int:
    return len(re.findall(r"\w+", text or ""))


def rows_of(path: str, blob: str, meta: dict, sets: dict, unsure: set) -> list:
    """Each talk row of one committed read, classified."""
    return classify(path, _git("cat-file", "-p", blob).decode("utf-8").splitlines(), meta, sets, unsure)


def classify(path: str, lines: list, meta: dict, sets: dict, unsure: set) -> list:
    """Each talk row of a read's lines, classified, with its place among the conversation's talk turns."""
    from cubbyllm.speech import turn_lang
    qs = sets.get(meta.get("set_sha256")) or sets.get(meta.get("read_sha256")) or {}
    fl, arm = flags(meta), meta.get("row") or meta.get("arm") or "?"
    out, place, prev = [], collections.Counter(), {}   # a conversation per door (one per read on a bench); fresh: one a row
    window = collections.defaultdict(lambda: collections.deque(maxlen=WINDOW))
    preset = (meta.get("preset") or {}).get("label") or "?"
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        x = json.loads(line)
        kind, reply, dropped, door = _row(x)
        if kind != "chat":
            continue
        q = {**x, **qs.get(x.get("id"), {})}
        text = q.get("text") or ""
        got = S.talk_kind(q, reply, unsure)
        lang = q.get("lang") or turn_lang.read(text)
        where = ("a fallback" if reply.strip() in unsure else
                 "after 0171's guard dropped drafts" if dropped else "the seat's draft")
        here = 0 if meta.get("fresh") else place[door]
        out.append({"read": path.rsplit("/", 1)[-1], "id": x.get("id"), "row": i, "talk_place": here, "door": door,
                    "after_echo": None if here == 0 else prev.get(door), "preset": preset,
                    "echoes_in_window": None if here == 0 else sum(window[door]),
                    "text": text, "reply": reply, "kind": got, "echo": got in ECHOES, "lang": lang,
                    "lang_by": "set" if q.get("lang") else "characters", "cls": q.get("cls") or q.get("wording") or "-",
                    "arm": arm, "flags_0171": fl["0171"], "flags_0173": fl["0173"], "fresh": bool(meta.get("fresh")),
                    "where": where, "turn_words": words(text), "turn_end": end_mark(text), "reply_words": words(reply),
                    "dropped": [{"why": d.get("why"), "draft": d.get("draft"),
                                 "echo": S.talk_kind(q, d.get("draft") or "", unsure) in ECHOES} for d in dropped]})
        place[door] += 1
        prev[door] = got in ECHOES
        if meta.get("fresh"):
            window[door].clear()
        else:
            window[door].append(got in ECHOES)
    return out


def bucket(n: int) -> str:
    return next(f"{a}-{b}" if a != b else str(a) for a, b in ((0, 0), (1, 3), (4, 9), (10, 19), (20, 39), (40, 79),
                                                                  (80, 10 ** 6)) if n <= b)


def paired(rows: list) -> dict:
    """The same turn in a fresh conversation and in a long one (0171's fresh reads against the others)."""
    by = collections.defaultdict(lambda: {True: [0, 0], False: [0, 0]})
    for r in rows:
        if not r["door"]:
            c = by[r["text"]][r["fresh"]]
            c[0] += r["echo"]
            c[1] += 1
    both = {t: v for t, v in by.items() if v[True][1] and v[False][1]}
    return {"turns in both": len(both),
            "echoed when fresh": sum(v[True][0] for v in both.values()), "fresh rows": sum(v[True][1] for v in both.values()),
            "echoed in a long one": sum(v[False][0] for v in both.values()),
            "long rows": sum(v[False][1] for v in both.values())}


def tally(rows: list, key) -> dict:
    c = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = key(r)
        c[k][0] += r["echo"]
        c[k][1] += 1
    return {str(k): {"echoes": e, "talk rows": n, "share": round(e / n, 3)} for k, (e, n) in sorted(c.items(), key=lambda kv: str(kv[0]))}


def sample(rows: list, n: int) -> list:
    """``n`` echoes of the benches, spread over the reads: half where an echo begins (none among the 4 talk replies
    before), half inside a run; each without its dropped drafts' text."""
    keep = ("read", "id", "talk_place", "echoes_in_window", "text", "reply", "kind", "lang", "cls", "flags_0171",
            "flags_0173", "fresh", "where", "turn_words", "reply_words")
    out = []
    for begins in (True, False):
        pool = [r for r in rows if r["echo"] and not r["door"] and (r["echoes_in_window"] in (None, 0)) == begins]
        step = max(1, len(pool) // max(1, n // 2))
        out += [{k: r[k] for k in keep} for r in pool[::step][: n // 2]]
    return out


def summary(rows: list, n_rows: int) -> dict:
    echoes = [r for r in rows if r["echo"]]
    by_text = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        by_text[r["text"]][0] += r["echo"]
        by_text[r["text"]][1] += 1
    texts = [t for t, (e, n) in by_text.items() if e]
    return {
        "talk rows": len(rows), "echoes": len(echoes), "by kind": dict(collections.Counter(r["kind"] for r in rows)),
        "by language": tally(rows, lambda r: r["lang"]),
        "by arm": tally(rows, lambda r: r["arm"]), "by door": tally(rows, lambda r: r["door"] or "bench"),
        "by 0171's flags": tally(rows, lambda r: r["flags_0171"]), "by 0173's flags": tally(rows, lambda r: r["flags_0173"]),
        "by place among talk turns": tally(rows, lambda r: bucket(r["talk_place"])),
        "by the talk reply before": tally(rows, lambda r: {None: "first", True: "an echo", False: "not an echo"}[r["after_echo"]]),
        "by language and place": tally(rows, lambda r: (r["lang"], bucket(r["talk_place"]))),
        "by class": tally(rows, lambda r: r["cls"]),
        "by echoes among the 4 talk replies before": tally(rows, lambda r: "first" if r["echoes_in_window"] is None
                                                            else r["echoes_in_window"]),
        "by language, none among the 4 before": tally([r for r in rows if r["echoes_in_window"] in (None, 0)],
                                                      lambda r: r["lang"]),
        "by preset": tally(rows, lambda r: r["preset"]),
        "the same turn, fresh or long": paired(rows),
        "by fresh conversation": tally(rows, lambda r: r["fresh"]),
        "by turn words": tally(rows, lambda r: min(r["turn_words"], 12)),
        "by turn end": tally(rows, lambda r: r["turn_end"]),
        "by language and end": tally(rows, lambda r: (r["lang"], r["turn_end"])),
        "where echoes are made": dict(collections.Counter(r["where"] for r in echoes)),
        "dropped drafts that echoed": sum(d["echo"] for r in rows for d in r["dropped"]),
        "dropped drafts": sum(len(r["dropped"]) for r in rows),
        "echo reply words": dict(sorted(collections.Counter(min(r["reply_words"], 12) for r in echoes).items())),
        "distinct turns": len(by_text), "distinct turns echoed": len(texts),
        "distinct turns echoed in every row they have": sum(1 for t in texts if by_text[t][0] == by_text[t][1]),
        "rows": sample(rows, n_rows),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", action="append", required=True)
    ap.add_argument("--sets", nargs="+", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--rows", type=int, default=20)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    sets, unsure, rows, seen = set_index(a.sets), S.unsure_lines(), [], {}
    for path, (blob, ref, meta_blob) in sorted(reads(a.ref).items()):
        meta = json.loads(_git("cat-file", "-p", meta_blob)) if meta_blob else {}
        got = rows_of(path, blob, meta, sets, unsure)
        if got:
            seen[path.rsplit("/", 1)[-1]] = {"ref": ref, "commit": (meta.get("commit") or "")[:8], "talk rows": len(got),
                                             "echoes": sum(r["echo"] for r in got), "set found": any(r["lang_by"] == "set" for r in got)}
        rows += got
    out = {"order": "0177", "item": 0, "refs": a.ref, "reads": seen, "all": summary(rows, a.rows),
           "doors of 0174 / 0176": summary([r for r in rows if r["door"]], 0),
           "benches": summary([r for r in rows if not r["door"]], 0)}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    s = out["all"]
    print(json.dumps({k: s[k] for k in ("talk rows", "echoes", "by kind", "where echoes are made", "distinct turns",
                                        "distinct turns echoed")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
