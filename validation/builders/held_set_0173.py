"""validation/builders/held_set_0173.py -- order 0173's acceptance set: Cowork's held rows with 0170's four wordings
added as the control (Cowork, 2026-12-28 11:15).

- **Cowork's rows** (``held_0173.jsonl``): read only when the file has the hash Cowork sent; kept byte for byte (each
  line as written, only its place moves).
- **The controls:** 0170's four wordings, ``--per`` each, drawn by 0171's generator (`talk_set_0171.build`, its
  control turns and greetings left out) with ``--salt``: subjects in no ``--spent`` set (pairs and texts; Cowork's
  file is one of them), each with its truth. A control whose subject is named in one of Cowork's rows, or whose id one
  of them holds, stops the build.
- **The order:** the combined lines shuffled with ``random.Random(salt)``.

    python -I validation/builders/held_set_0173.py <held_0173.jsonl> <held sha256> <entities_all.jsonl> <out dir> \\
        --salt S --per 10 --spent <sets...> [--order 0177]

``--order``: the order the set is for, in its meta (0173 by default; order 0177 builds its set the same way).

Beside the set, ``set.meta.json``: the salt, Cowork's file's hash, the spent sets by name, the rows by class and the
set's own hash (from the file's bytes, written with "\\n" line ends).

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talk_set_0171 as T  # noqa: E402

__wiring__ = "STANDALONE"


def held_lines(path: str, sha: str) -> list[str]:
    """Cowork's rows, each line as written (no line end), after the file's hash is checked."""
    raw = pathlib.Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != sha:
        raise SystemExit(f"{pathlib.Path(path).name}: hash {got}, not the one sent ({sha})")
    return [x for x in raw.decode("utf-8").split("\n") if x.strip()]


def combine(held: list[str], controls: list[dict], salt: str) -> list[str]:
    """Cowork's lines unchanged and the controls' lines, shuffled with ``random.Random(salt)``."""
    rows = [json.loads(x) for x in held]
    ids = {r["id"] for r in rows}
    texts = " \n ".join(r.get("text") or "" for r in rows).lower()
    for c in controls:
        if c["id"] in ids:
            raise SystemExit(f"a control's id is one of the held rows': {c['id']}")
        if c.get("subj") and str(c["subj"]).lower() in texts:
            raise SystemExit(f"a control's subject is named in a held row: {c['id']}")
    lines = list(held) + [json.dumps(c, ensure_ascii=False) for c in controls]
    random.Random(salt).shuffle(lines)
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("held")
    ap.add_argument("held_sha")
    ap.add_argument("src_all")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--per", type=int, required=True, help="rows a wording")
    ap.add_argument("--spent", nargs="+", required=True, help="every earlier set, Cowork's file among them")
    ap.add_argument("--order", default="0173", help="the order the set is for (its meta)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    held = held_lines(a.held, a.held_sha)
    if not any(pathlib.Path(s).resolve() == pathlib.Path(a.held).resolve() for s in a.spent):
        raise SystemExit("Cowork's file must be among --spent: its texts are out of the draw")
    from tier_set_0155 import humans, spent_pairs
    import loop_wrongs_0150 as L
    spent, people, texts = spent_pairs(a.spent), humans(a.src_all), T.spent_texts(a.spent)
    print({k: len(v) for k, v in people.items()}, "people;", len(spent), "spent pairs", flush=True)
    controls = T.build(L.Store(), people, a.salt, spent, a.per, texts, per_control=0, per_hi=0)
    lines = combine(held, controls, a.salt)
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    rows = [json.loads(x) for x in lines]
    meta = {"order": a.order, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "per": a.per,
            "held": pathlib.Path(a.held).name, "held_sha256": a.held_sha, "held_rows": len(held),
            "controls": len(controls), "wordings": T.WORDINGS, "spent": [T.Z.name_of(x) for x in a.spent],
            "spent_pairs": len(spent), "rows": len(rows), "by class": dict(collections.Counter(r["cls"] for r in rows)),
            "set_sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    (pathlib.Path(a.out) / "set.meta.json").write_bytes((json.dumps(meta, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(len(rows), "rows", meta["by class"], "sha256", meta["set_sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
