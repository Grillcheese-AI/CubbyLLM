"""launch_0161 -- test boxes that start and stop themselves (order 0161): the launcher, run at home.

    python validation/pod/launch_0161.py up --block selfcheck --until self --commit <12 hex> [--zone Z] [--watch]
    python validation/pod/launch_0161.py watch | down | sweep [--dry]

It uses a named profile (``launch_0161.local.json``: profile, region, bucket; git-ignored) and no key. What it may
start is ``launch_0161/blocks.json``: a block names its launch template, its plan, its prefix and its phases.

- ``up`` sweeps first, then **refuses** (``refusals``) while the block's plan has no ``session_ceiling_usd``, while a
  tagged box is up, for a type that is not the template's, for a template that is not what the order asks (its type,
  shutdown ``terminate``, IMDSv2, no key, no spot, a role), or when ``--commit`` names no archive of the prefix. It
  passes the template and tags only (the box reads them, ``user_data.sh``); EC2's own refusal is said in a line.
- ``watch`` reads the state on S3 (phase, the self-check, ``waiting``, ``ended``) until the box ends.
- ``down`` terminates every tagged box.
- ``sweep`` (``sweep_choices``) terminates a tagged box older than its ceiling's hours, or whose state on S3 says its
  work is over since it was launched (``ended``, ``finished``, or ``waiting`` after its ``--until``: nothing types the
  next line on a box no one can reach). It deletes tagged volumes and interfaces left with no box.

Wired: STANDALONE (the home side's entry point; ``launch_0161_setup.py`` sets the account up once).
"""
from __future__ import annotations

import argparse
import calendar
import json
import os
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from launch_0161_aws import UP_STATES, Aws, AwsError, code_commit, code_commits  # noqa: E402

__wiring__ = "STANDALONE"

REPO = os.path.dirname(os.path.dirname(HERE))
BLOCKS = os.path.join(HERE, "launch_0161", "blocks.json")
LOCAL = os.path.join(HERE, "launch_0161.local.json")
SKEW_S = 120                                         # a box's clock against EC2's launch time
GRACE_S = 300                                        # past the ceiling's hours before sweep ends a box


def load_blocks(path: str = BLOCKS) -> dict:
    return json.load(open(path, encoding="utf-8"))


def load_local(path: str | None = None, need=("profile", "region", "bucket")) -> dict:
    """The local file; ``need`` its keys that must be there (the setup needs ``admin_profile``, not the launcher's)."""
    path = path or LOCAL                                # read at the call, so a test can point it elsewhere
    if not os.path.exists(path):
        raise SystemExit(f"no {os.path.basename(path)}: the profile, the region and the bucket live there "
                         "(launch_0161_setup.py writes it; it is git-ignored)")
    cfg = json.load(open(path, encoding="utf-8"))
    missing = [k for k in need if not cfg.get(k)]
    if missing:
        raise SystemExit(f"{os.path.basename(path)} has no {', '.join(missing)}")
    return cfg


def load_plan(block: dict, repo: str = REPO) -> dict:
    return json.load(open(os.path.join(repo, block["plan"]), encoding="utf-8"))


def ceiling_hours(plan: dict) -> float | None:
    """The session's hours, the kit's way: the ceiling's dollars over the hourly price. None while either is unset."""
    if not plan.get("session_ceiling_usd") or not plan.get("usd_per_hour"):
        return None
    return float(plan["session_ceiling_usd"]) / float(plan["usd_per_hour"])


def template_faults(want_type: str, data: dict, tag: dict) -> list[str]:
    """What in a launch template is not what the order asks, in words; empty when a box may start from it."""
    if not data:
        return ["the launch template does not exist"]
    bad = []
    if data.get("InstanceType") != want_type:
        bad.append(f"its type is {data.get('InstanceType')}, not {want_type}")
    if data.get("InstanceInitiatedShutdownBehavior") != "terminate":
        bad.append("its shutdown behaviour is not `terminate`: a box that stops itself would keep its disk's charge")
    if (data.get("MetadataOptions") or {}).get("HttpTokens") != "required":
        bad.append("IMDSv2 is not required")
    if (data.get("MetadataOptions") or {}).get("InstanceMetadataTags") != "enabled":
        bad.append("instance tags are not readable in the metadata: the box could not learn its block")
    if data.get("KeyName"):
        bad.append(f"it names an SSH key ({data['KeyName']})")
    if data.get("InstanceMarketOptions"):
        bad.append("it asks for a market option (spot): on demand only")
    if not (data.get("IamInstanceProfile") or {}).get("Name") and not (data.get("IamInstanceProfile") or {}).get("Arn"):
        bad.append("it names no instance role")
    if not data.get("UserData"):
        bad.append("it has no start-up script")
    for spec in ("instance", "volume"):
        tags = {t["Key"]: t["Value"] for s in data.get("TagSpecifications") or [] if s.get("ResourceType") == spec
                for t in s.get("Tags") or []}
        if any(tags.get(k) != v for k, v in tag.items()):
            bad.append(f"it does not tag the {spec} {tag}")
    return bad


def refusals(name: str, until: str, itype: str | None, blocks: dict, plan: dict | None, template: dict,
             up_boxes: list[dict], code: str | None, zone: str | None = None) -> list[str]:
    """Why ``up`` starts nothing, in words; empty when it may. Pure: the caller reads the plan, the template, the
    tagged boxes that are up and the prefix's code archive."""
    block = (blocks.get("blocks") or {}).get(name)
    if block is None:
        return [f"no block named {name!r} (the blocks: {', '.join(sorted(blocks.get('blocks') or {}))})"]
    bad = []
    tpl = blocks["templates"][block["template"]]
    if until not in block["until"]:
        bad.append(f"--until {until} is not one of this block's phases ({', '.join(block['until'])})")
    if plan is None or ceiling_hours(plan) is None:
        bad.append(f"the plan {block['plan']} has no session_ceiling_usd: the ceiling is Nick's, written in the "
                   "plan before a launch")
    if itype and itype != tpl["type"]:
        bad.append(f"the type {itype} is outside the template {tpl['name']} ({tpl['type']})")
    if zone and zone not in tpl.get("zones", []):                # the zones the type is offered in, from blocks.json
        bad.append(f"{tpl['type']} is not offered in {zone} (the template's zones: {', '.join(tpl.get('zones', []))})")
    bad += [f"the template {tpl['name']}: {f}" for f in template_faults(tpl["type"], template, blocks["tag"])]
    for b in up_boxes:
        bad.append(f"a tagged box is up: {b['id']} ({b['type']}, {b['state']}, block "
                   f"{b['tags'].get('block', '?')}); one at a time")
    if not code:
        bad.append(f"no code archive under {block['prefix']}/code/ (launch_0161_setup.py stage puts it there)")
    return bad


def _utc(stamp: str | None) -> float | None:
    """The kit's ``%F %T`` (the box's clock, UTC on the image) as seconds."""
    try:
        return calendar.timegm(time.strptime(stamp or "", "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return None


def over_on_s3(state: dict | None, launched: float, until: str | None) -> str | None:
    """Why the state on S3 says this box's work is over, or None. Only a record written since the box was launched
    counts: the state outlives the box that wrote it. A plan with ``hold`` keeps an ended or waiting box (Nick, 12-31)."""
    if not state:
        return None
    since, held = launched - SKEW_S, bool((state.get("plan") or {}).get("hold"))   # held: its ceiling's hours end it
    e = state.get("ended") or {}
    if not held and (_utc(e.get("at")) or 0) >= since:
        return f"the state says it ended in phase {e.get('phase')} at {e.get('at')}"
    if (_utc(state.get("finished")) or 0) >= since:
        return f"the state says it finished at {state['finished']}"
    w = state.get("waiting") or {}
    if not held and (_utc(w.get("since")) or 0) >= since and (until is None or w.get("after") == until):
        return f"the state says it has waited after {w.get('after')} since {w.get('since')}: no next line can reach it"
    return None


def sweep_choices(boxes: list[dict], volumes: list[dict], interfaces: list[dict], states: dict, now: float,
                  default_hours: float = 1.0) -> list[dict]:
    """What sweep ends, each with why. ``states`` maps a prefix to its state on S3 (or None). A box's ceiling is its
    ``ceiling_h`` tag (written by ``up``); one without it gets ``default_hours``."""
    out = []
    for b in boxes:
        if b["state"] not in UP_STATES or b["state"] == "shutting-down":
            continue
        try:
            hours = float(b["tags"].get("ceiling_h") or default_hours)
        except ValueError:
            hours = default_hours
        age_h = (now - b["launched"]) / 3600
        why = None
        if now - b["launched"] > hours * 3600 + GRACE_S:
            why = f"it is {age_h:.2f} h old, past its ceiling's {hours:.2f} h"
        elif b["state"] == "stopped":
            why = "it is stopped: a stopped box still bills its disk"
        else:
            why = over_on_s3(states.get(b["tags"].get("prefix")), b["launched"], b["tags"].get("until"))
        if why:
            out.append({"kind": "instance", "id": b["id"], "why": why})
    gone = {c["id"] for c in out}
    for kind, items in (("volume", volumes), ("interface", interfaces)):
        for x in items:
            if x["state"] == "available" and not (set(x["attached"]) - gone):
                out.append({"kind": kind, "id": x["id"], "why": f"a tagged {kind} with no box"})
    return out


def do_sweep(aws, cfg: dict, blocks: dict, dry: bool = False, say=print) -> list[dict]:
    tag = blocks["tag"]
    boxes = aws.instances(tag)
    states = {p: aws.state(cfg["bucket"], p) for p in {b["tags"].get("prefix") for b in boxes} if p}
    choices = sweep_choices(boxes, aws.volumes(tag), aws.interfaces(tag), states, time.time())
    say(f"sweep: {len(boxes)} tagged box(es); {len(choices)} thing(s) to end" + (" (dry: nothing is ended)" if dry else ""))
    for c in choices:
        say(f"  {c['kind']} {c['id']}: {c['why']}")
        if not dry:
            {"instance": lambda i: aws.terminate([i]), "volume": aws.delete_volume,
             "interface": aws.delete_interface}[c["kind"]](c["id"])
    return choices


def cmd_up(a, aws, cfg, blocks, say=print) -> int:
    do_sweep(aws, cfg, blocks, say=say)
    block = (blocks.get("blocks") or {}).get(a.block)
    plan = template = commit = None
    if block:
        try:
            plan = load_plan(block)
        except (OSError, ValueError):
            plan = None
        template = aws.template(blocks["templates"][block["template"]]["name"])
        keys = aws.keys(cfg["bucket"], f"{block['prefix']}/code/")
        commit, archives = code_commit(keys, block["prefix"], a.commit), code_commits(keys, block["prefix"])
    up_boxes = [b for b in aws.instances(blocks["tag"]) if b["state"] in UP_STATES]
    bad = refusals(a.block, a.until, a.type, blocks, plan, template or {}, up_boxes, commit, a.zone)
    if block and not commit and archives:                        # several archives, or a --commit not among them
        bad = [b for b in bad if not b.startswith("no code archive")]
        bad.append(f"{block['prefix']}/code/ holds {', '.join(archives)}: --commit names the one to run")
    if bad:
        say("up: refused, nothing is started:\n  - " + "\n  - ".join(bad))
        return 2
    hours = ceiling_hours(plan)
    tags = dict(blocks["tag"], order=block["order"], block=a.block, until=a.until, prefix=block["prefix"],
                commit=commit, ceiling_h=f"{hours:.4f}")
    tpl = blocks["templates"][block["template"]]
    if a.dry:
        say(f"up (dry): would start one {tpl['type']} from {tpl['name']} in {a.zone or 'a zone EC2 picks'} "
            f"with the tags {tags}")
        return 0
    try:
        box = aws.launch(tpl["name"], tags, uuid.uuid4().hex, zone=a.zone)
    except AwsError as e:                                        # no capacity, a limit: EC2's words, not a traceback
        return say(f"up: EC2 refused, nothing is started: {e}") or 3
    stop = time.strftime("%F %T UTC", time.gmtime(box["launched"] + hours * 3600))
    say(f"up: {box['id']} ({box['type']}, {box.get('az')}), block {a.block}, --until {a.until}, commit {commit}; "
        f"ceiling ${plan['session_ceiling_usd']} = {hours:.2f} h, so its hard stop is by {stop}")
    return cmd_watch(a, aws, cfg, blocks, say) if a.watch else 0


def cmd_watch(a, aws, cfg, blocks, say=print, sleep=time.sleep) -> int:
    """The state on S3 and the box's own state, said when they change, until no tagged box is up."""
    seen, t0 = None, time.time()
    while True:
        boxes = [b for b in aws.instances(blocks["tag"]) if b["state"] in UP_STATES]
        prefixes = {b["tags"].get("prefix") for b in boxes} or ({a.prefix} if getattr(a, "prefix", None) else set())
        for p in sorted(x for x in prefixes if x):
            st = aws.state(cfg["bucket"], p) or {}
            now = {"boxes": [(b["id"], b["state"]) for b in boxes], "phase": st.get("phase"), "done": st.get("done"),
                   "self_check": st.get("self_check"), "waiting": st.get("waiting"), "ended": st.get("ended"),
                   "os_stop": (st.get("os_stop") or {}).get("cmd")}
            if now != seen:
                say(f"[{time.strftime('%H:%M:%S')}] {p}: " + json.dumps(now, default=str))
                seen = now
        if not boxes:
            say("watch: no tagged box is up")
            return 0
        if time.time() - t0 > a.timeout * 60:
            say(f"watch: {a.timeout} minutes passed and a box is still up; `sweep` or `down` ends it")
            return 3
        sleep(a.every)


def cmd_down(a, aws, cfg, blocks, say=print) -> int:
    ids = [b["id"] for b in aws.instances(blocks["tag"]) if b["state"] in UP_STATES and b["state"] != "shutting-down"]
    say(f"down: terminating {len(ids)} tagged box(es) {ids}")
    if ids:
        aws.terminate(ids)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    up = sub.add_parser("up")
    up.add_argument("--block", required=True)
    up.add_argument("--until", required=True)
    up.add_argument("--type", default=None, help="refused unless it is the template's own type")
    up.add_argument("--commit", default=None, help="12 hex digits, an archive in the prefix; needed if it has several")
    up.add_argument("--zone", default=None, help="the placement, one of the template's zones; default: EC2 picks")
    up.add_argument("--dry", action="store_true")
    up.add_argument("--watch", action="store_true")
    w = sub.add_parser("watch")
    w.add_argument("--prefix", default=None, help="read this prefix's state even when no box is up")
    for p in (up, w):
        p.add_argument("--every", type=float, default=15.0)
        p.add_argument("--timeout", type=float, default=90.0, help="minutes")
    sub.add_parser("down")
    sub.add_parser("sweep").add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    cfg, blocks = load_local(), load_blocks()
    aws = Aws(cfg["profile"], cfg["region"])
    if a.cmd == "sweep":
        do_sweep(aws, cfg, blocks, dry=a.dry)
        return 0
    return {"up": cmd_up, "watch": cmd_watch, "down": cmd_down}[a.cmd](a, aws, cfg, blocks)


if __name__ == "__main__":
    sys.exit(main())
