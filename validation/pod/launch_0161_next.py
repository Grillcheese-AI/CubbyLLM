"""launch_0161_next -- hand a held box its next line (order 0161; Nick, 2026-12-31: "hold on to it"; Cowork 05:21).

    python validation/pod/launch_0161_next.py next --block rate_g6e --commit <12 hex> --until rate [--dry]

It writes ``<prefix>/next/line.json``: a nonce, the commit, ``["--until", <phase>]``, who and when. The box checks
the line again itself (``kit_0144_next.check``) and takes only the archive staged under its own session's ``code/``
whose sha256 matches; this command refuses first (``refusals``) when:
- the commit is not 12 hex digits, or its archive and ``.sha256`` are not staged under the block's prefix;
- ``--until`` is not one the box takes (``kit_0144_next.ALLOWED_UNTIL``), or is done and the kit would skip it;
- no tagged box of the block's prefix is up, or that session's plan on S3 has no ``hold``;
- that session's state says it is in a phase (not waiting and not ended): a line is taken only in the wait.
``--dry`` says the line and writes nothing. The write needs ``s3:PutObject`` on ``<prefix>/next/*`` for the
launcher's profile (not in its policy before order 0161's next-line ruling: an ``identity`` run, on Nick's go).

Wired: STANDALONE (Code A's command, at home).
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import launch_0161 as L  # noqa: E402
from kit_0144_next import AGAIN, ALLOWED_UNTIL, COMMIT, LINE, MAX_CEILING_USD  # noqa: E402
from launch_0161_aws import UP_STATES, Aws, code_commits  # noqa: E402

__wiring__ = "STANDALONE"


def refusals(block: dict, commit: str, until: str, keys: list[str], boxes: list[dict], state: dict | None,
             ceiling_usd: float | None = None) -> list[str]:
    """Why no line goes up (empty: it may). ``keys`` are the prefix's keys; ``boxes`` the tagged boxes. With a ceiling,
    an ``--until`` already done is the ceiling-only line (the box moves its stop and runs nothing)."""
    prefix, bad = block["prefix"], []
    if not COMMIT.match(commit or ""):
        bad.append(f"the commit {commit!r} is not 12 hex digits")
    elif commit not in code_commits(keys, prefix):
        bad.append(f"code-{commit}.tar.gz and its .sha256 are not staged under {prefix}/code/")
    if until not in ALLOWED_UNTIL:
        bad.append(f"--until {until} is not one the box takes ({', '.join(ALLOWED_UNTIL)})")
    elif until not in AGAIN and until in ((state or {}).get("done") or []) and ceiling_usd is None:
        bad.append(f"--until {until} is done in this session: the kit would skip it and run on past it")
    up = [b for b in boxes if b["state"] in UP_STATES and b["state"] != "shutting-down" and b["tags"].get("prefix") == prefix]
    if not up:
        bad.append(f"no tagged box of {prefix} is up")
    if not ((state or {}).get("plan") or {}).get("hold"):
        bad.append(f"the session {prefix}'s plan on S3 has no hold: its box takes no line")
    elif not ((state or {}).get("waiting") or (state or {}).get("ended")):
        bad.append(f"the session {prefix} is in phase {(state or {}).get('phase')}: a line is taken only in the wait")
    return bad


def line_for(commit: str, until: str, now: float | None = None, ceiling_usd: float | None = None) -> dict:
    t = now or time.time()
    return {"nonce": f"{int(t)}-{secrets.token_hex(4)}", "commit": commit, "argv": ["--until", until],
            "by": "launch_0161_next", "at": time.strftime("%F %T", time.gmtime(t)),
            **({"ceiling_usd": float(ceiling_usd)} if ceiling_usd is not None else {})}


def cmd_next(a, aws, cfg, blocks, say=print) -> int:
    block = blocks["blocks"].get(a.block)
    if block is None:
        say(f"next: no block {a.block}")
        return 2
    prefix = block["prefix"]
    bad = refusals(block, a.commit, a.until, aws.keys(cfg["bucket"], f"{prefix}/code/"), aws.instances(blocks["tag"]),
                   aws.state(cfg["bucket"], prefix), getattr(a, "ceiling_usd", None))
    if bad:
        say("next: refused, nothing is written:\n  - " + "\n  - ".join(bad))
        return 3
    c = getattr(a, "ceiling_usd", None)
    if c is not None and not 0 < c <= MAX_CEILING_USD:
        say(f"next: refused, nothing is written:\n  - --ceiling-usd {c:g} is not in (0, {MAX_CEILING_USD:g}] (Nick's)")
        return 3
    line = line_for(a.commit, a.until, ceiling_usd=c)
    say(f"next{' (dry)' if a.dry else ''}: {prefix}/{LINE} = {json.dumps(line)}")
    if a.dry:
        return 0
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "line.json")
        json.dump(line, open(p, "w", encoding="utf-8"))
        aws.call("s3", "cp", p, f"s3://{cfg['bucket']}/{prefix}/{LINE}", "--only-show-errors", parse=False)
    say(f"next: written; the box reads it within a minute (watch shows its state's next)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("next")
    n.add_argument("--block", required=True)
    n.add_argument("--commit", required=True, help="12 hex digits, staged under the block's prefix")
    n.add_argument("--until", required=True)
    n.add_argument("--ceiling-usd", type=float, default=None, help="the session's new ceiling: Nick's number only")
    n.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    cfg, blocks = L.load_local(), L.load_blocks()
    return cmd_next(a, Aws(cfg["profile"], cfg["region"]), cfg, blocks)


if __name__ == "__main__":
    sys.exit(main())
