"""Order 0160's development rows (ruling 8), spent rows only: 0159's probe (40), its 320's 80 unseen rows and its 30
"Où est né(e) X ?" rows (`seen_ne`). Each row keeps its question and its truth; its class is 0160's for its wording
(`event_set_0160.WORDING`), and its id says where it comes from (`p59_` the probe, `a59_` the 320).

    python -I validation/builders/dev_0160.py <0159's acceptance set.jsonl> <0159's probe set.jsonl> <out dir>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from event_set_0160 import WORDING  # noqa: E402

__wiring__ = "STANDALONE"


def rows_of(acc: str, probe: str) -> list:
    src = [("a59_", r) for r in map(json.loads, open(acc, encoding="utf-8"))
           if r["id"].startswith(("unseen_", "seen_ne_"))]
    src += [("p59_", r) for r in map(json.loads, open(probe, encoding="utf-8"))]
    out = []
    for tag, r in src:
        cls = WORDING.get(r.get("wording"))
        if cls is None:
            raise SystemExit(f"{r['id']}: no 0160 class reads its wording {r.get('wording')!r}")
        out.append({**r, "id": tag + r["id"], "cls": cls, "kind": cls, "from": r["cls"]})
    return out


def main(argv=None) -> int:
    acc, probe, out = (argv or sys.argv[1:])[:3]
    sys.stdout.reconfigure(encoding="utf-8")
    rows = rows_of(acc, probe)
    os.makedirs(out, exist_ok=True)
    p = pathlib.Path(out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "rows", dict(collections.Counter(r["cls"] for r in rows)), p, "sha256",
          hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
