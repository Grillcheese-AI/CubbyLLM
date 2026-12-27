"""validation/count_0171.py -- order 0171's item 0, from the logs only (no read, no card): over every read since 0158,
plain included, the talk replies that carry a template slot, the talk replies that repeat the question, and the talk
rows that differ between two reads of one set at one commit; by arm, wording and language.

- **A talk row:** ``rec.kind == "chat"``; its reply is ``rec.reply``.
- **A slot:** a form in ``SLOTS`` ("[...]", "{...}", "<...>", "$N", "%s", "___"). The code's own templates are
  f-strings, so a slot in a reply is the model's text, not a template left unfilled.
- **An echo:** the reply, case, punctuation and spacing set aside, is the question or contains it (the order's rule).
  **A near echo** is counted apart: not an echo, and the two folded strings are at least ``NEAR`` alike
  (``difflib``). That rule was written after rows were seen ("lieu d'origine d'…", "Pourrait-tu …").
- **A chain:** a slot or an echo whose previous talk reply in the same read was one too. A talk turn's prompt carries
  the previous talk exchange (``chat_state.with_history``, ``history_turns = 1``), so one can lead to the next.
- **Two reads of one set at one commit:** the same ``set_sha256``, the same ``commit`` and no code file dirty in
  either. Rows that are talk in both are compared. Each differing row gets a cause, by its position in each read:
  - the talk turns before it differ (the draw count, which seeds the draft: ``chat_draws._draw``);
  - its previous talk exchange differs;
  - both;
  - neither (the same position and the same previous exchange, drawn otherwise).

    python validation/count_0171.py <reads folder> [<more folders>...] --out <count.json> [--since 2026-12-25]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import difflib
import itertools
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import count_0169 as C  # noqa: E402  (the set index)
import count_0170 as B  # noqa: E402  (the read list, the arm, the wording, the language)

__wiring__ = "STANDALONE"

SLOTS = {
    "[word]": re.compile(r"\[[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ_ ]{0,30}\]"),
    "{word}": re.compile(r"\{[A-Za-z_][\w ]{0,30}\}|\{\d*\}"),
    "<word>": re.compile(r"<[A-Za-z_][\w ]{0,30}>"),
    "$N": re.compile(r"\$\d+\b|\$[A-Za-z_]\w*"),
    "%s": re.compile(r"%[sd]\b"),
    "___": re.compile(r"_{3,}"),
}
NEAR = 0.85
_PUNCT = re.compile(r"[^\w]+", re.U)


def fold(s: str) -> str:
    return " ".join(_PUNCT.sub(" ", (s or "").lower().replace("’", "'")).split())


def slot(reply: str) -> str | None:
    """The first slot form the reply carries, or None."""
    for name, rx in SLOTS.items():
        if rx.search(reply or ""):
            return name
    return None


def echo(reply: str, text: str) -> str | None:
    """'echo' when the folded reply is or holds the folded question, 'near' when it is NEAR alike, else None."""
    r, q = fold(reply), fold(text)
    if not r or not q:
        return None
    if q in r:
        return "echo"
    return "near" if difflib.SequenceMatcher(None, r, q).ratio() >= NEAR else None


def walk(p: str) -> list:
    """A read's rows in read order, each with its talk position and its previous talk exchange."""
    out, before, prev = [], 0, None
    for line in open(p, encoding="utf-8"):
        d = json.loads(line)
        rec = d.get("rec") or {}
        talk = rec.get("kind") == "chat"
        out.append({"id": d.get("id") or "", "text": d.get("text") or "", "talk": talk,
                    "reply": (rec.get("reply") or "") if talk else None, "before": before, "prev": prev})
        if talk:
            before, prev = before + 1, (d.get("text") or "", rec.get("reply") or "")
    return out


def code_key(meta: dict):
    """(set, commit) when the read's code is clean, else None (not 'at one commit')."""
    dirty = [f for f in meta.get("dirty_files") or [] if not f.startswith("??")]
    if dirty or not meta.get("commit") or not meta.get("set_sha256"):
        return None
    return meta["set_sha256"], meta["commit"]


def count(folders: list, benches: str, since: str, keep: int = 20) -> dict:
    idx = C.set_rows(benches)
    paths = sorted(B.all_reads(folders, since), key=lambda p: B.meta_of(p).get("started") or "")
    said, talk_rows, reads, groups = [], collections.Counter(), {}, collections.defaultdict(list)
    for p in paths:
        meta, b = B.meta_of(p), os.path.basename(p)
        flags = {k: v for k, v in (meta.get("flags") or {}).items() if k.startswith("CB_")}
        arm = B.arm_of(flags)
        rows = walk(p)
        reads[b] = {"arm": arm, "flags": flags, "rows": {(r["id"], r["text"]): r for r in rows}}
        if (k := code_key(meta)) is not None:
            groups[k].append(b)
        last = None
        for r in rows:
            if not r["talk"]:
                continue
            q = idx.get((r["id"], r["text"]))
            wording, lang = B.wording_of(q, r["id"]), B.lang_of(q, r["text"])
            talk_rows[arm] += 1
            s, e = slot(r["reply"]), echo(r["reply"], r["text"])
            if s or e:
                said.append({"read": b, "commit": (meta.get("commit") or "")[:8], "arm": arm, "id": r["id"],
                             "text": r["text"], "reply": r["reply"], "slot": s, "echo": e, "wording": wording,
                             "lang": lang, "talk turn": r["before"], "chain": last is not None})
            last = (s or e) if (s or e) else None
    differ, compared = [], collections.Counter()
    for (sha, commit), names in groups.items():
        for a, b in itertools.combinations(sorted(set(names)), 2):
            ra, rb = reads[a]["rows"], reads[b]["rows"]
            for key in ra.keys() & rb.keys():
                x, y = ra[key], rb[key]
                if not (x["talk"] and y["talk"]):
                    continue
                compared[(a, b)] += 1
                if x["reply"] == y["reply"]:
                    continue
                seed, prev = x["before"] != y["before"], x["prev"] != y["prev"]
                cause = ("both" if seed and prev else "the draw count" if seed else
                         "the previous exchange" if prev else "neither")
                q = idx.get(key)
                differ.append({"reads": [a, b], "commit": commit[:8], "id": key[0], "text": key[1],
                               "replies": [x["reply"], y["reply"]], "talk turn": [x["before"], y["before"]],
                               "same flags": reads[a]["flags"] == reads[b]["flags"], "cause": cause,
                               "arms": f"{reads[a]['arm']} / {reads[b]['arm']}",
                               "wording": B.wording_of(q, key[0]), "lang": B.lang_of(q, key[1])})
    tally = lambda rs, *ks: dict(collections.Counter(" | ".join(str(r[k]) for k in ks) for r in rs).most_common())
    slots = [r for r in said if r["slot"]]
    echoes = [r for r in said if r["echo"] == "echo"]
    near = [r for r in said if r["echo"] == "near"]
    return {
        "reads": len(paths), "since": since, "talk rows, by arm": dict(talk_rows),
        "slots said": len(slots), "slots, by form": tally(slots, "slot"), "slots, by arm": tally(slots, "arm"),
        "slots, by wording": tally(slots, "wording", "lang"), "slots, in a chain": sum(r["chain"] for r in slots),
        "slots, distinct replies": tally(slots, "reply"),
        "echoes said": len(echoes), "echoes, by arm": tally(echoes, "arm"),
        "echoes, by wording": tally(echoes, "wording", "lang"), "echoes, in a chain": sum(r["chain"] for r in echoes),
        "near echoes (a rule written after rows were seen)": len(near),
        "near echoes, by wording": tally(near, "wording", "lang"),
        "reads at one commit, grouped": {f"{s[:8]} @ {c[:8]}": len(set(n)) for (s, c), n in groups.items()
                                        if len(set(n)) > 1},
        "talk rows compared (in both reads of a pair)": sum(compared.values()),
        "talk rows that differ": len(differ), "differ, by cause": tally(differ, "cause"),
        "talk rows compared, same flags in both reads": sum(n for (a, b), n in compared.items()
                                                            if reads[a]["flags"] == reads[b]["flags"]),
        "differ, same flags": sum(d["same flags"] for d in differ),
        "differ, by wording": tally(differ, "wording", "lang"), "differ, by arms": tally(differ, "arms"),
        "rows": {"slots": B.first(slots)[:keep // 4], "echoes": B.first(echoes)[:keep // 4],
                 "near echoes": B.first(near)[:keep // 4], "differ": differ[:keep // 4]},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("reads", nargs="+", help="the reads' folders (validation/logs of each checkout)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", default="2026-12-25", help="the first read's date (0158's reads: 2026-12-25)")
    ap.add_argument("--benches", default=None, help="default: $CUBBY_DATASETS/benches")
    ap.add_argument("--keep", type=int, default=20, help="rows kept in the log (a quarter of each kind)")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    out = count(a.reads, a.benches or os.path.join(value("CUBBY_DATASETS"), "benches"), a.since, a.keep)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "slots, distinct replies")},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
