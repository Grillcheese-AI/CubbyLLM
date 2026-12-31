"""dash_box -- order 0182's dashboard on the box: the kit's state as the page reads it, written every minute, mirrored
to S3 every 5 minutes, and served on 127.0.0.1 (``dash_view``), reached through Session Manager's port forwarding.

The kit starts it when its plan has a ``dash`` key (absent: nothing here runs, and the kit is as before):

    "dash": {"port": 8790, "every_s": 60, "mirror_s": 300}

What each field of the state (``dash_state``) is read from:
- ``job``: the instance's tags (IMDSv2: ``job``, ``order``, ``block``, ``until``, ``prefix``; ``up`` writes them),
  else the plan's ``order`` and the kit's ``--until``; the id is the job's tag, else the session's prefix.
- ``step``, ``loss``, ``tokens_per_s``, ``steps_per_s``: the newest ``*_metrics.jsonl`` under the kit's ``runs/``
  (the trainer's records: ``loss``, ``tok_s``, ``hours``; ``val`` as its ``_mix``); ``steps_total`` from its
  ``sized`` record, else the arm's ``steps_total`` record, else 0 (unknown: the page then shows the ceiling's time).
- ``card``: ``nvidia-smi``; a box without a card shows zeros. ``box``: the instance type, and its boot (the clock's).
- ``spend``: the session's hours (the kit's clock) times the plan's price; the ceiling is the plan's
  ``session_ceiling_usd``; the program's is ``ledger.json`` on the remote's ``dash/`` (``spent_before_usd``, the
  earlier jobs', written by the queue) plus this job's, against the envelopes of ``jobs.json``.
- ``probe`` and ``generations``: the trainer's ``gen`` and ``gen_every`` records (none yet: an empty list).
A field that can't be read is said in ``unread`` and the state is still written; the mirror is ``dash/state.json``
under the session's prefix. A failed write or mirror is said once and retried; it never stops the kit.

Wired: STANDALONE (``kit_0144.py`` starts it on a plan with ``dash``; the page is ``dash_view``'s).
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import subprocess
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
import dash_state  # noqa: E402
import dash_view  # noqa: E402

__wiring__ = "STANDALONE"

JOBS = os.path.join(HERE, "jobs.json")
IMDS = "http://169.254.169.254/latest"
TAGS = ("job", "order", "block", "until", "prefix")


def iso(t: float) -> str:
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def imds(path: str, timeout: float = 1.0) -> str | None:
    """One value of the instance's metadata (IMDSv2), or None off a box."""
    try:
        put = urllib.request.Request(f"{IMDS}/api/token", method="PUT",
                                     headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"})
        token = urllib.request.urlopen(put, timeout=timeout).read().decode()
        get = urllib.request.Request(f"{IMDS}/meta-data/{path}", headers={"X-aws-ec2-metadata-token": token})
        return urllib.request.urlopen(get, timeout=timeout).read().decode().strip()
    except (OSError, ValueError):
        return None


def box_tags() -> dict:
    """The instance's tags the page names, and its type; {} off a box."""
    if imds("instance-id") is None:
        return {}
    out = {k: v for k in TAGS if (v := imds(f"tags/instance/{k}")) is not None}
    out["type"] = imds("instance-type") or ""
    return out


def card(run=subprocess.run) -> dict:
    """The card's use and memory from ``nvidia-smi``; zeros on a box without one."""
    try:
        p = run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=20)
        use, used, total = (float(x) for x in p.stdout.splitlines()[0].split(","))
        return {"use_pct": use, "mem_used_gb": round(used / 1024, 2), "mem_total_gb": round(total / 1024, 2)}
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return {"use_pct": 0.0, "mem_used_gb": 0.0, "mem_total_gb": 0.0}


def newest_metrics_file(runs: str) -> str | None:
    files = glob.glob(os.path.join(runs, "**", "*_metrics.jsonl"), recursive=True)
    return max(files, key=os.path.getmtime) if files else None


def run_name(path: str | None) -> str:
    """``k0144_pair_tied_metrics.jsonl`` -> ``pair_tied``: the run the page's numbers come from."""
    name = os.path.basename(path or "")[: -len("_metrics.jsonl")]
    return name[len("k0144_"):] if name.startswith("k0144_") else name


def newest_metrics(runs: str) -> list[dict]:
    path = newest_metrics_file(runs)
    if not path:
        return []
    rows = []
    for line in open(path, encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except ValueError:                           # a line the trainer is still writing
            pass
    return rows


def from_metrics(rows: list[dict]) -> dict:
    """The trainer's records as the state's training fields."""
    vals = {r["step"]: r["val"].get("_mix") for r in rows if isinstance(r.get("val"), dict) and "step" in r}
    train = [r for r in rows if "loss" in r and "step" in r]
    loss = [{"step": r["step"], "train": r["loss"],
             "val": vals.get(r["step"]) if isinstance(vals.get(r["step"]), (int, float)) else None} for r in train]
    sized = [r for r in rows if r.get("event") in ("sized", "steps_total") and isinstance(r.get("steps"), int)]
    sps = 0.0
    if len(train) >= 2 and train[-1].get("hours", 0) > train[-2].get("hours", 0):
        sps = (train[-1]["step"] - train[-2]["step"]) / ((train[-1]["hours"] - train[-2]["hours"]) * 3600)
    gens = [dict(g, step=r["step"]) for r in rows if isinstance(r.get("gen"), list) for g in r["gen"]]
    every = [r for r in rows if r.get("event") == "gen_every"]
    probe = {"every": every[-1]["every"], "share_pct": float(every[-1].get("share_pct", 0.0)),
             "widened": bool(every[-1].get("widened"))} if every else {"every": 500, "share_pct": 0.0, "widened": False}
    if every and isinstance(every[-1].get("full_every"), int):      # the rate phase's plan (0182's ruling B)
        probe["full_every"] = every[-1]["full_every"]
    total = sized[-1]["steps"] if sized else 0
    out = {"step": train[-1]["step"] if train else 0, "steps_total": total, "steps_per_s": round(sps, 4), "loss": loss,
           "tokens_per_s": float(train[-1].get("tok_s", 0.0)) if train else 0.0, "probe": probe, "generations": gens}
    if train:                                        # the trainer's step line (Nick, 2026-12-31: "add the details")
        last = {k: train[-1][k] for k in ("step", "phase", "loss", "lr", "gnorm", "tok_s", "tokens", "hours", "mfu", "eta_h")
                if k in train[-1]}
        if "eta_h" not in last and total and sps > 0:
            last["eta_h"] = round((total - last["step"]) / sps / 3600, 3)
        out["latest"] = last
    v = [r for r in rows if isinstance(r.get("val"), dict) and "step" in r]
    if v:
        ev = v[-1]["val"]
        out["val_latest"] = {"step": v[-1]["step"], "mix": ev.get("_mix"), "copy": ev.get("_copy"),
                             "domains": {k: x for k, x in ev.items() if not k.startswith("_") and isinstance(x, (int, float))}}
    return out


def envelopes(path: str = JOBS) -> list[dict]:
    try:
        return list(json.load(open(path, encoding="utf-8"))["envelopes"])
    except (OSError, ValueError, KeyError):
        return []


def collect(ctx, now: float, tags: dict, card_now: dict, spent_before: float, envs: list[dict]) -> dict:
    """The page's state of this box, now."""
    plan, clock = ctx.plan, ctx.clock
    path = newest_metrics_file(ctx.runs)
    m = from_metrics(newest_metrics(ctx.runs))
    job_usd = round(clock.used_h() * plan["usd_per_hour"], 2)
    st = {"written": iso(now),
          "job": {"id": tags.get("job") or tags.get("prefix") or ctx.remote.name(),
                  "order": tags.get("order") or str(plan.get("order", "")), "block": tags.get("block", ""),
                  "until": tags.get("until") or getattr(ctx, "until", "") or ""},
          **{k: m[k] for k in ("step", "steps_total", "steps_per_s", "loss", "tokens_per_s", "probe", "generations")},
          **({"run": run_name(path)} if path else {}), **{k: m[k] for k in ("latest", "val_latest") if k in m},
          "card": card_now, "box": {"type": tags.get("type", ""), "started": iso(clock.t0)},
          "spend": {"job_usd": job_usd, "ceiling_usd": float(plan["session_ceiling_usd"]),
                    "program_usd": round(spent_before + job_usd, 2), "price_usd_h": float(plan["usd_per_hour"]),
                    "envelopes": envs},
          "sample": False}
    st["unread"] = dash_state.check(st)
    return st


class Board:
    """The writer: the state every ``every_s`` to ``<work>/dash/state.json``, the mirror every ``mirror_s``."""

    def __init__(self, ctx, every_s: float = 60, mirror_s: float = 300, port: int | None = 8790) -> None:
        self.ctx, self.every_s, self.mirror_s = ctx, every_s, mirror_s
        self.local = os.path.join(ctx.work, "dash", "state.json")
        os.makedirs(os.path.dirname(self.local), exist_ok=True)
        self.tags, self.envs, self.spent_before = box_tags(), envelopes(), self._spent_before()
        self.stopped, self.mirrored, self.said = threading.Event(), 0.0, set()
        self.server = dash_view.make_server(lambda: dash_state.load(self.local), port) if port is not None else None

    def _spent_before(self) -> float:
        tmp = os.path.join(self.ctx.work, "dash", "ledger.json")
        try:
            if self.ctx.remote.exists("dash/ledger.json"):
                self.ctx.remote.get("dash/ledger.json", tmp)
                return float(json.load(open(tmp, encoding="utf-8")).get("spent_before_usd", 0.0))
        except Exception as e:                       # noqa: BLE001 -- said; the program's line is then this job's
            self._say("the ledger", e)
        return 0.0

    def _say(self, what: str, e) -> None:
        if what not in self.said:
            self.said.add(what)
            print(f"dash: {what} failed ({e}); retried, the kit goes on", flush=True)

    def write(self, now: float | None = None) -> dict:
        st = collect(self.ctx, now or time.time(), self.tags, card(), self.spent_before, self.envs)
        tmp = self.local + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(st, f, ensure_ascii=False)
        os.replace(tmp, self.local)
        return st

    def mirror(self) -> None:
        self.ctx.remote.put(self.local, "dash/state.json")
        self.mirrored = time.time()

    def tick(self) -> None:
        for what, fn in (("the state", self.write),
                         ("the mirror", lambda: time.time() - self.mirrored >= self.mirror_s and self.mirror())):
            try:
                fn()
            except Exception as e:                   # noqa: BLE001 -- the page is for watching: never the kit's end
                self._say(what, e)

    def run(self) -> None:
        while not self.stopped.is_set():
            self.tick()
            self.stopped.wait(self.every_s)

    def start(self) -> "Board":
        threading.Thread(target=self.run, name="dash-writer", daemon=True).start()
        if self.server is not None:
            threading.Thread(target=self.server.serve_forever, name="dash-page", daemon=True).start()
        return self

    def stop(self) -> None:
        """The last state and its mirror, whatever the kit's end."""
        self.stopped.set()
        self.mirrored = 0.0
        self.tick()


def start(ctx) -> Board | None:
    """The kit's hook: a Board when the plan has ``dash``, else None (nothing runs)."""
    cfg = ctx.plan.get("dash")
    if not cfg:
        return None
    return Board(ctx, cfg.get("every_s", 60), cfg.get("mirror_s", 300), cfg.get("port", 8790)).start()


def stop(board) -> None:
    if board is not None:
        board.stop()
