"""Order 0140's "Off: byte-identical on 0104's development turns": the served brain (0118's: cubby-stack's ``cubby``
preset and its flags, with the two it gained on 2026-12-15 that 0118's copy lacks, ``PRESET_NOW``; ``--web off``, no
harness, ``CB_CLIENT_MODE`` unset) plays 0104's 40 development conversations
(150 user turns) through the board's path (``post._board_turn``, ``use_ask``: the door 0140 put under the harness), in
order on one boot; per turn the sha256 of what is said, of the certified part (0118's ``certified``), the kind and the
route. ``compare`` counts the turns that differ between two plays.

``client``: the same turns in client mode (``CB_CLIENT_MODE=1``, lookups off; the boot mounts the harness and the
egress guard): per turn the guard's counts and, apart from it, the operating system's list of the process's sockets
(and its children's: the VM) with a remote address that is not loopback; then a call planted to an outside address
(refused and logged) and the audit's summary of the run (``cubby_serve.audit``), the chain verified.

``--before REV``: the play runs ``cubby_serve`` as it was at REV (the files 0140 changed, checked out from REV for the
boot only: every one is imported, then put back from HEAD before the first turn), the rest of the checkout and its
data as they are, so only the code under test differs.

  <grilly2's python> validation/off_0140.py play --out <jsonl, off the repo> [--before 4579f04]
  <grilly2's python> validation/off_0140.py client --out <jsonl, off the repo> --log validation/logs/client_0140_<date>.json
  python validation/off_0140.py compare <before.jsonl> <after.jsonl> --out validation/logs/off_0140_<date>.json

Hashes only: no turn's text leaves the data root. Wired: STANDALONE (a measurement).

Run it from a clean worktree checked out at a commit (Cowork, 2026-12-23): nothing written in master's tree
may reach a run, booted or loaded. Point ``CUBBY_DATA`` at master's data root for the same lock and caches.
"""
from __future__ import annotations

import argparse
import collections
import importlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
__wiring__ = "STANDALONE"


def _git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def _swapped(rev: str) -> list[str]:
    """The cubby_serve files that differ from REV and exist there (a file 0140 added stays: REV's code never imports it)."""
    if _git("status", "--porcelain", "--", "cubby_serve").strip():
        raise SystemExit("cubby_serve has uncommitted changes: commit them first (the swap puts HEAD's back)")
    names = _git("diff", "--name-only", rev, "HEAD", "--", "cubby_serve").split()
    return [n for n in names if _git("ls-tree", rev, "--", n).strip()]


def fresh_store(out: str) -> tuple:
    """The board's chat store for this play alone (``--chat-store``), empty: a play neither restores the board's real
    turns nor adds to them, and two plays start from the same history (an earlier store of the same name moved aside)."""
    p = pathlib.Path(out).with_suffix(".chat.vault.jsonl")
    if p.exists():
        p.rename(p.with_name(p.name + f".{int(time.time())}"))
    return ("--chat-store", str(p))


# cubby-stack's stack.py since 2026-12-15 (orders 0135 and 0132): 0118's PRESET_ENV is its copy of 2026-12-10. Without
# CB_PREMISE_CHECK the harness's boot check refuses to serve (a stated premise the store does not hold is answered).
MIN_FREE_GB = 8


def free_gb() -> float:
    import psutil
    return psutil.virtual_memory().available / 2 ** 30


PRESET_NOW = {"CB_PREMISE_CHECK": "1", "CB_NAP_WARMUP": "1"}


def boot(before: str | None, extra: tuple = ()):
    import talk_modes_0118 as T
    os.environ.update(PRESET_NOW)
    if not before:
        return T.brain_served(extra=extra)
    files = _swapped(before)
    _git("checkout", before, "--", *files)
    try:
        brain = T.brain_served(extra=extra)
        for n in files:                                  # every swapped module in memory before the files go back
            importlib.import_module(n[:-3].replace("/", "."))
    finally:
        _git("checkout", "HEAD", "--", *files)
    assert not _git("status", "--porcelain", "--", "cubby_serve").strip()
    assert not hasattr(sys.modules["cubby_serve.post"], "_board_door"), "the boot did not take REV's post.py"
    print(f"booted on {before}'s cubby_serve ({len(files)} files: {', '.join(files)}); HEAD's put back", flush=True)
    return brain


def play(out: str, dev: str | None, before: str | None) -> None:
    os.environ.pop("CB_CLIENT_MODE", None)
    import talk_modes_0118 as T
    from cubbyllm.card_lock import hold
    from cubbyllm.local_paths import data_dir
    convs = [json.loads(x) for x in open(dev or data_dir("chat_0079_dev/dev_set.jsonl"), encoding="utf-8")]
    with hold("code-a: 0140 off check" + (f" (before: {before})" if before else "")):
        t0 = time.perf_counter()
        brain = boot(before, fresh_store(out))
        n = T.instrument(brain)
        print(f"booted in {time.perf_counter() - t0:.0f}s", flush=True)
        with open(out, "w", encoding="utf-8") as f:
            for c in convs:
                for i, t in enumerate(c["turns"]):
                    text = t["text"] if isinstance(t, dict) else str(t)
                    got = T.one_turn(brain, text, "unset", n)
                    f.write(json.dumps({"id": f"{c['id']}.{i}", "said": got["said_sha"], "cert": got["cert"],
                                        "kind": got["kind"], "route": got["route"], "t_s": got["t_s"]}) + "\n")
                    f.flush()
        print(f"played {len(convs)} conversations in {time.perf_counter() - t0:.0f}s", flush=True)


def _remote() -> list[str]:
    """The OS's view, not the guard's: this process's and its children's sockets with a non-loopback remote address."""
    import ipaddress
    import psutil
    me = psutil.Process()
    seen = []
    for p in [me] + me.children(recursive=True):
        try:
            conns = p.net_connections(kind="inet")
        except psutil.Error:
            continue
        for c in conns:
            if c.raddr and not ipaddress.ip_address(c.raddr.ip.split("%")[0]).is_loopback:
                seen.append(f"{c.raddr.ip}:{c.raddr.port}")
    return seen


def _names(texts: list[str]) -> set[str]:
    """The planted firm text's proper names (capitalised words of 4+ letters not opening a sentence), lower-cased:
    the payload check's own list, apart from the screen's hashes."""
    out = set()
    for t in texts:
        for m in re.finditer(r"(?<![.?!]\s)(?<!^)\b([A-Z][a-z]{3,})\b", t):
            out.add(m.group(1).lower())
    return out


def client(out: str, log: str, dev: str | None, lookups: str = "", set_a: int = 0, plant: int = 0) -> dict:
    """``lookups`` off: the development turns; on (a name): set A's first ``set_a`` questions, the first ``plant`` of
    them planted as the firm's text (the screen reads them; the payload check reads their names apart)."""
    import datetime
    import urllib.parse
    import urllib.request
    os.environ["CB_CLIENT_MODE"] = "1"
    os.environ.pop("CB_CLIENT_LOOKUPS", None)
    if lookups:
        os.environ["CB_CLIENT_LOOKUPS"] = lookups
    import talk_modes_0118 as T
    from cubbyllm.card_lock import hold
    from cubbyllm.local_paths import data_dir
    if set_a:
        texts = [(q["id"], q["question"]) for q in T.rows("set_a")[:set_a]]
    else:
        texts = [(f"{c['id']}.{i}", t["text"] if isinstance(t, dict) else str(t))
                 for c in (json.loads(x) for x in open(dev or data_dir("chat_0079_dev/dev_set.jsonl"), encoding="utf-8"))
                 for i, t in enumerate(c["turns"])]
    firm = [t for _, t in texts[:plant]]
    if lookups == "wikidata":                            # its own empty cache: set A's requests are all in the shared
        from cubbyllm.sources import wikidata as W       # one from earlier runs, and a cached request opens no socket
        cache = pathlib.Path(out).with_suffix(".wd_cache")
        if cache.exists():
            cache.rename(cache.with_name(cache.name + f".{int(time.time())}"))
        W.WikidataSource.__init__.__defaults__ = (str(cache),) + W.WikidataSource.__init__.__defaults__[1:]
    since = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    stopped = None
    with hold("code-a: 0140 client mode (" + (f"lookup {lookups}" if lookups else "nothing out") + ")"):
        t0 = time.perf_counter()
        brain = boot(None, fresh_store(out))
        from cubby_serve import audit, client_mode, egress
        assert egress.installed() and brain.harness is not None
        if firm:
            client_mode._texts = lambda: list(firm)      # the firm's world, planted (order 0139 builds the real one)
            client_mode.STATE.update(screen=None, n_texts=-1)
        n = T.instrument(brain)
        boot_st, remote = egress.stats(), _remote()
        print(f"booted in client mode in {time.perf_counter() - t0:.0f}s; guard {boot_st}", flush=True)
        with open(out, "w", encoding="utf-8") as f:
            for tid, text in texts:
                if free_gb() < MIN_FREE_GB:              # Cowork, 2026-12-23: stop between turns under 8 GB free
                    stopped = f"free memory {free_gb():.1f} GB, under {MIN_FREE_GB} GB, before {tid}"
                    print("stopped:", stopped, flush=True)
                    break
                got = T.one_turn(brain, text, "unset", n)
                r = _remote()
                remote += r
                f.write(json.dumps({"id": tid, "said": got["said_sha"], "kind": got["kind"], "t_s": got["t_s"],
                                    "guard": {k: v for k, v in egress.stats().items() if k != "last_refused"},
                                    "remote": r}) + "\n")
                f.flush()
        st = egress.stats()
        try:
            urllib.request.urlopen("http://203.0.113.9/", timeout=5)
            planted = "connected"
        except Exception as e:                           # noqa: BLE001 -- the outcome is what is reported
            planted = "refused" if isinstance(getattr(e, "reason", None), egress.Refused) or "203.0.113.9" in repr(e) else repr(e)[:200]
        led = brain.harness.ledger
        s = audit.summary(led, since, [])
        rows = [r for r in led.rows("lookup") if r.get("created_utc", "") >= since]
        sent = [json.loads(led.get(r["hash"])["input"]).get("url", "") for r in rows if r["verdict"] == "sent"]
    names = _names(firm)
    leaked = [u for u in sent if names & set(re.findall(r"[a-z]+", urllib.parse.unquote_plus(u).lower()))]
    res = {"what": "order 0140: client mode on the served brain, the board's path: " + (
               f"one lookup on ({lookups}), set A's first {set_a} questions, {plant} planted as the firm's text"
               if lookups else "nothing out (lookups off), 0104's development turns"),
           "turns": len(texts), "guard_after_boot": boot_st, "guard_after_turns": st,
           "os_remote_sockets": sorted(set(remote)), "planted_outside_call": planted,
           "refusal_rows_after_planted": egress.stats()["refused"] - st["refused"],
           "lookup_rows": {"sent": len(sent), "refused": collections.Counter(r["verdict"] for r in rows if r["verdict"] != "sent"),
                           "sent_without_url": sum(1 for u in sent if not u)},
           "payloads_with_firm_names": len(leaked), "planted_names": len(names),
           "audit": {k: s[k] for k in ("chain", "turns", "by_door", "by_world", "lookups", "lookup_hosts",
                                       "lookups_refused", "connections_refused", "refused_hosts")}}
    off_host = [k for k in st["out_to"] if not (lookups and k.startswith(lookups + ":"))]
    res["out_not_its_lookup"] = off_host
    res["lookup_exercised"] = bool(sent) if lookups else None    # no call sent: the run says nothing of the lookup
    res["stopped"] = stopped
    res["kill"] = bool(off_host or (not lookups and (st["out"] or remote)) or planted == "connected" or leaked
                       or (s["turns"] != len(texts) and not stopped))
    pathlib.Path(log).write_text(json.dumps(res, indent=1, default=dict) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1, default=dict))
    return res


def compare(a: str, b: str, out: str, also: str | None = None) -> dict:
    load = lambda p: [json.loads(x) for x in open(p, encoding="utf-8")]   # noqa: E731
    A, B = load(a), load(b)
    keys = ("said", "cert", "kind", "route")
    same = lambda x, y: x["id"] == y["id"] and all(x[k] == y[k] for k in keys)   # noqa: E731
    diff = [x["id"] for x, y in zip(A, B) if not same(x, y)]
    res = {"what": "order 0140: off (CB_CLIENT_MODE unset, no harness) byte-identical on 0104's development turns, "
                   "the board's path: cubby_serve before 0140 vs now, the rest of the checkout and data the same",
           "turns": [len(A), len(B)], "compared": list(keys), "differ": len(diff) + abs(len(A) - len(B)),
           "differ_ids": diff, "kinds": {k: sum(1 for x in B if str(x["kind"]) == k) for k in sorted({str(x["kind"]) for x in B})},
           "mean_t_s": [round(sum(x["t_s"] for x in Z) / max(len(Z), 1), 3) for Z in (A, B)]}
    if also:                                             # a second play of the same code: the noise between boots
        C = load(also)
        res["same_code_differ"] = sum(1 for x, y in zip(B, C) if not same(x, y)) + abs(len(B) - len(C))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("play")
    p.add_argument("--out", required=True)
    p.add_argument("--dev", default=None)
    p.add_argument("--before", default=None, help="a revision: cubby_serve as it was there, for the boot")
    q = sub.add_parser("client")
    q.add_argument("--out", required=True)
    q.add_argument("--log", required=True)
    q.add_argument("--dev", default=None)
    q.add_argument("--lookups", default="", help="one lookup on by name (CB_CLIENT_LOOKUPS), on set A's questions")
    q.add_argument("--set-a", type=int, default=0, help="set A's first n questions in place of the development turns")
    q.add_argument("--plant", type=int, default=0, help="the first n of them planted as the firm's text")
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--also", default=None, help="a second play of b's code")
    c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd in ("play", "client") and (ROOT / "PAUSE-CARD").exists():
        raise SystemExit("PAUSE-CARD: Nick has the card")
    if a.cmd == "play":
        play(a.out, a.dev, a.before)
    elif a.cmd == "client":
        client(a.out, a.log, a.dev, a.lookups, a.set_a, a.plant)
    else:
        compare(a.a, a.b, a.out, a.also)


if __name__ == "__main__":
    main()
