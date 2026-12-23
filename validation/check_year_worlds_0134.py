"""validation/check_year_worlds_0134.py -- order 0134, 1i's worlds: a real mount into MoWM, one question end to end
(Cowork, 2026-12-23, 15:01: "a real mount into MoWMPossibility, in MoWM's environment, through the subprocess
bridge 0145 already uses").

    python validation/check_year_worlds_0134.py

The worlds' served lines come from ``cubbyllm.worlds.year_worlds`` (the table); MoWM's interpreter
(``$CUBBY_MOWM``, ``cubby_serve.laws_bridge._paths``) runs ``mowm_year_worlds_driver.py``, JSON in and out, as the
laws bridge does. Importing MoWM's router starts the Vulkan device (grilly), so it runs under the card's lock.
Writes ``validation/logs/year_worlds_mowm_<date>.json``.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubby_serve.laws_bridge import _paths  # noqa: E402
from cubbyllm.card_lock import hold  # noqa: E402
from cubbyllm.local_paths import expand  # noqa: E402
from cubbyllm.worlds.year_worlds import YearWorlds, line  # noqa: E402
from cubbyllm.worlds.year_worlds_say import answer, routed  # noqa: E402

__wiring__ = "STANDALONE"

WORLDS = ["Central Europe@1815", "Central Europe@1816", "Central Europe@1817", "North China@1816", "Europe@1816",
          "Arctic@1816", "France@1816"]
QUESTION = "What was the 1816 summer like in Central Europe?"


def main() -> None:
    w = YearWorlds()
    worlds = {n: [line(f) for f in w.world(n.rsplit("@", 1)[0], int(n.rsplit("@", 1)[1]))] for n in WORLDS}
    root, py = _paths()
    req = {"table": expand("$CUBBY_MODELS/fastword_table_v4.npz"), "worlds": worlds, "question": QUESTION}
    with hold("code-c: 0134 year worlds in MoWM (seconds)"):
        p = subprocess.run([py, str(ROOT / "validation" / "mowm_year_worlds_driver.py")], cwd=root, text=True,
                           input=json.dumps(req), capture_output=True, encoding="utf-8", timeout=600)
    got = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else {"error": p.stderr[-2000:]}
    ours = answer(w, QUESTION, lang="en")
    via = routed(w, QUESTION, lambda t: (got.get("routed"), got.get("score"), got.get("margin")), lang="en")
    out = {"order": "0134", "check": "1i's worlds mounted in MoWM", "date": dt.date.today().isoformat(),
           "worlds": {n: len(v) for n, v in worlds.items()}, "question": QUESTION, "mowm": got,
           "routed_right": got.get("routed") == "Central Europe@1816",
           "year_worlds_answer": ours.text,
           "routed_answer": {"asks": via.asks, "text": via.text, "facts": len(via.facts)}}
    (ROOT / "validation" / "logs" / f"year_worlds_mowm_{out['date']}.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
