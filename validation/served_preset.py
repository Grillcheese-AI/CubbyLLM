"""validation/served_preset.py -- the served ``cubby`` preset, read from cubby-stack, for every bench that boots it.

Order 0151: the harness kept its own copy of the preset (``talk_modes_0118.PRESET_ARGS``), and the copy drifted from
the one the stack serves. There is no copy now: ``preset()`` reads the preset through the stack's own ``Stack`` (its
``stack.json`` and its built-in presets, as ``cubby-stack start`` reads them) and ``preset_argv`` (the function that
builds the brain's command line), so a bench boots what people talk to.

- **Where the stack is:** ``$CUBBY_STACK`` (the environment, then ``paths.local.json``), else a ``cubby-stack``
  checkout beside this one (or beside any folder above it, so a worktree under ``validation/logs`` finds it).
- **What a log records:** ``record()``: the preset's name, its arguments with the models' folder left as
  ``{models}`` (no local path goes into a committed log), its flags, and one hash of the two (``sha``).
- **A pin:** ``expect`` (or ``CB_PRESET_SHA``) is the hash a run started on; a boot whose preset hashes otherwise
  stops, naming both. A run that names its raw output (``log``) keeps each boot's record beside it
  (``<log>.booted.jsonl``) and pins the first one's hash, so every chunk of one read boots one Cubby; its reader puts
  ``booted(log)`` into the committed log.
- **The Python:** the stack boots the brain with its own (``brain_python``: ``brain.python`` in ``stack.json``); a bench
  run in another stops, since the seats load through what that Python holds (the entity seat needs grilly2's
  ``grilly.infer``; a run in CubbyLLM's own environment failed 276 of 600 turns on it, 0147's first baseline).
- **The data root, checked before the boot:** ``CUBBY_DATA`` must hold the key and the caches the served brain reads
  (``NEEDS``); else the boot stops, so a worktree never gets a new key or an empty cache written into it.

Wired: STANDALONE (validation only; ``talk_modes_0118.brain_served`` and ``exp_0092_serving`` call it).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

__wiring__ = "STANDALONE"

ROOT = Path(__file__).resolve().parents[1]
NAME = "cubby"
NEEDS = ("host.key", "hdc_world.sqlite", "wikidata_cache", "web_cache")   # what the served brain reads, not writes
PIN = "CB_PRESET_SHA"


def stack_dir() -> Path:
    """The cubby-stack checkout: ``$CUBBY_STACK``, else a ``cubby-stack`` beside this checkout or a folder above it."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from cubbyllm.local_paths import value
    named = value("CUBBY_STACK")
    found = [Path(named)] if named else [p / "cubby-stack" for p in ROOT.parents]
    for d in found:
        if (d / "cubbystack" / "stack.py").is_file():
            return d
    raise SystemExit("no cubby-stack checkout found (set CUBBY_STACK, or keep it beside this checkout): the "
                     "served preset is read from it, never copied")


def _stack():
    d = str(stack_dir())
    if d not in sys.path:
        sys.path.insert(0, d)
    from cubbystack.stack import Stack, default_home
    st = Stack(default_home())                          # reads stack.json; writes nothing
    if NAME not in st.cfg["brain"]["presets"]:
        raise SystemExit(f"cubby-stack has no {NAME!r} preset")
    return st


def sha(args: list, env: dict) -> str:
    return hashlib.sha256(json.dumps({"args": list(args), "env": dict(sorted(env.items()))},
                                     sort_keys=True).encode("utf-8")).hexdigest()


def record(st=None) -> dict:
    """What a log says it booted: the preset as written (``{models}`` kept), its flags, and their hash."""
    p = (st or _stack()).cfg["brain"]["presets"][NAME]
    if p.get("command"):
        raise SystemExit(f"the {NAME!r} preset is a command, not cubby_serve's arguments: a bench can't boot it")
    args, env = list(p.get("args", [])), dict(p.get("env", {}))
    return {"preset": NAME, "label": p.get("label"), "args": args, "env": env, "sha": sha(args, env)}


def check_data_root() -> Path:
    """The data root, before the boot: it must hold ``NEEDS``, or the run stops (no new key, no empty cache)."""
    from cubbyllm.local_paths import data_dir, value
    root = data_dir()
    missing = [n for n in NEEDS if not (root / n).exists()]
    if missing:
        raise SystemExit(f"the data root {'(CUBBY_DATA) ' if value('CUBBY_DATA') else '(not set: the default) '}"
                         f"lacks {', '.join(missing)}: point CUBBY_DATA at the folder that holds the data (master's "
                         f"standin/data/out), so the server reads the key and the caches and writes none here")
    return root


def preset(expect: str | None = None) -> tuple[list, dict, dict]:
    """The served preset: ``(argv for cubby_serve's parser, its flags, record())``; stops when ``expect`` (or
    ``CB_PRESET_SHA``) names another hash."""
    st = _stack()
    rec = record(st)
    python = getattr(st, "brain_python", None)          # the stack boots the brain in its own Python: so must a bench
    if callable(python) and Path(python()).resolve() != Path(sys.executable).resolve():
        raise SystemExit("this bench runs in another Python than the one the stack boots the brain with (brain.python "
                         "in stack.json, else CubbyLLM's own environment): run it with that Python, so the seats load as served")
    want = expect or os.environ.get(PIN)
    if want and want != rec["sha"]:
        raise SystemExit(f"the stack's {NAME!r} preset is not the one this run started on: it hashes {rec['sha'][:12]}, "
                         f"the run pinned {want[:12]} (a chunk of one read must boot one Cubby; start a new read)")
    if not st.models():
        from cubbyllm.local_paths import value
        os.environ.setdefault("CUBBY_MODELS", value("CUBBY_MODELS") or "")
    argv = st.preset_argv(NAME, 0)                      # [python, -m, cubby_serve, *args, --host, h, --port, p]
    if argv[1:3] != ["-m", "cubby_serve"] or argv[-4] != "--host" or argv[-2] != "--port":
        raise SystemExit(f"cubby-stack's command line has another shape than this reader knows: {argv[:3]} ... {argv[-4:]}")
    return argv[3:-4], dict(rec["env"]), rec


def sidecar(log) -> Path:
    return Path(str(log) + ".booted.jsonl")


def booted(log) -> list[dict]:
    """The presets a run's boots booted, one per hash, with the first and last boot's time (``[]``: none recorded)."""
    p, out = sidecar(log), {}
    for r in (json.loads(x) for x in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []) if x.strip()):
        o = out.setdefault(r["sha"], {k: r[k] for k in ("preset", "label", "args", "env", "sha")} | {"first": r["at"], "boots": 0})
        o["last"], o["boots"] = r["at"], o["boots"] + 1
    return list(out.values())


def boot(extra: tuple = (), expect: str | None = None, env: dict | None = None, log=None):
    """The served brain booted from the stack's preset (``--web off``: no key in a measurement), after the data-root
    check; ``env``: flags a bench adds on top; ``log``: the run's raw output, whose first boot pins the preset.
    Returns ``(brain, record())``."""
    import time
    from cubby_serve import cli
    check_data_root()
    before = booted(log) if log else []
    args, flags, rec = preset(expect or (before[0]["sha"] if before else None))
    os.environ.update(flags, **(env or {}))
    ap = cli.parser()
    brain = cli.boot(ap.parse_args(args + ["--web", "off"] + list(extra)), ap)
    brain.preset_record = rec
    if log:
        sidecar(log).parent.mkdir(parents=True, exist_ok=True)
        with open(sidecar(log), "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), **rec}) + "\n")
    return brain, rec


__all__ = ["boot", "booted", "check_data_root", "preset", "record", "sha", "sidecar", "stack_dir", "NEEDS", "PIN"]
