"""sim_0161 -- order 0161's test 5b: the launcher's permissions in IAM's policy simulator, no real attempt.

Code M's 49 cases of 2026-12-25 (its note 3) were kept in ``validation/logs/``, which its code archive leaves out;
they are written again in ``launch_0161/sim_cases.json`` from that note and ``policy_launcher.json`` (Code A,
2026-12-30, on Cowork's 23:04).

    python validation/pod/sim_0161.py --profile <Nick's own sign-in> [--bucket <the bucket>] [--region us-east-1]
        [--aws <the aws command>] [--out validation/logs/launch_0161_policy_sim_<date>.json]
        [--file-only] [--only <case id>,<case id>,...]

Every call is a read: ``sts get-caller-identity`` (the account id, held in memory and written nowhere; a root sign-in
is refused), ``ec2 describe-launch-templates`` (the two templates' ids), then ``iam simulate-principal-policy`` on
the user ``cubby-launcher`` for each case, or ``iam simulate-custom-policy`` on the policy files filled in (the
budget's cases). The results are written with the account id, the bucket and the templates' ids put back to their
placeholders. The bucket, when not given, is read from the git-ignored ``launch_0161.local.json`` (Cowork, 23:22:
its name goes in no note, log or commit). Exit 0 when every case is as wanted, 1 when one is not, 2 when refused.

``--file-only`` puts every case to ``simulate-custom-policy`` on ``policy_launcher.json`` filled in, alone (the
budget's cases keep their files): the policy file as written, before it is in the account (Cowork, 23:43, step 1 of
the paired policy). ``--only`` runs the cases named, in the cases file's order.

Wired: STANDALONE (run by hand with Nick's own sign-in: never the launcher's, never root).
"""
from __future__ import annotations

import argparse
import copy
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import launch_0161 as L  # noqa: E402
import launch_0161_setup as SETUP  # noqa: E402
from launch_0161_aws import Aws  # noqa: E402

__wiring__ = "STANDALONE"

CASES = os.path.join(HERE, "launch_0161", "sim_cases.json")
MASKED = ("account", "bucket", "lt_cpu", "lt_gpu", "lt_gpu_g6e")   # every template id (lt_gpu_g6e: ruling 7)


def local_bucket(path: str | None = None) -> str | None:
    """The bucket from the launcher's local file (git-ignored), or None when the file or the key is absent."""
    try:
        return json.load(open(path or L.LOCAL, encoding="utf-8")).get("bucket") or None
    except FileNotFoundError:
        return None


def load_cases(path: str = CASES) -> dict:
    return json.load(open(path, encoding="utf-8"))


def fill(x, v: dict, arns: dict):
    """A case's strings with '@name' read from the ARNs and every '<name>' filled; a placeholder left is an error."""
    if isinstance(x, dict):
        return {k: fill(y, v, arns) for k, y in x.items()}
    if isinstance(x, list):
        return [fill(y, v, arns) for y in x]
    if not isinstance(x, str):
        return x
    s = arns[x[1:]] if x.startswith("@") else x
    for k, val in v.items():
        s = s.replace(f"<{k}>", str(val))
    if re.search(r"<[a-z_]+>", s):
        raise SystemExit(f"a placeholder is left unfilled: {s}")
    return s


def case_of(spec: dict, case: dict) -> dict:
    """The case with its base under it: the base's action, resources and context, the case's own over them."""
    out = copy.deepcopy(spec["bases"].get(case.get("base"), {}))
    ctx = dict(out.get("context") or {}, **(case.get("context") or {}))
    for k in case.get("drop") or []:
        ctx.pop(k, None)
    out.update({k: case[k] for k in ("action", "resources") if k in case}, context=ctx)
    return out


def request(spec: dict, case: dict, v: dict) -> dict:
    c = fill(case_of(spec, case), v, spec["arns"])
    entries = [{"ContextKeyName": k, "ContextKeyValues": [val], "ContextKeyType": t}
               for k, (t, val) in sorted(c["context"].items())]
    return {"ActionNames": [c["action"]], "ResourceArns": c["resources"], "ContextEntries": entries}


def decision(out: dict) -> tuple[str, list]:
    """allowed only when every resource is allowed; else denied. The decisions by resource."""
    got = []
    for r in out.get("EvaluationResults") or []:
        per = r.get("ResourceSpecificResults") or []
        got += [[x.get("EvalResourceName"), x.get("EvalResourceDecision")] for x in per] or \
               [[r.get("EvalResourceName"), r.get("EvalDecision")]]
    return ("allowed" if got and all(d == "allowed" for _, d in got) else "denied"), got


def simulate(aws, spec: dict, case: dict, v: dict, user_arn: str) -> dict:
    body = request(spec, case, v)
    if case.get("custom"):
        body["PolicyInputList"] = [SETUP.filled(name, v) for name in case["custom"]]
        args = ["iam", "simulate-custom-policy"]
    else:
        body["PolicySourceArn"] = user_arn
        args = ["iam", "simulate-principal-policy"]
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "case.json")
        json.dump(body, open(path, "w", encoding="utf-8"))
        return aws.call(*args, "--cli-input-json", "file://" + path)


def masked(x, v: dict):
    """The results with the account id, the bucket and the templates' ids back to their placeholders."""
    s = json.dumps(x)
    for k in MASKED:
        if v.get(k):
            s = s.replace(str(v[k]), f"<{k}>")
    if re.search(r"(?<!\d)\d{12}(?!\d)", s):
        raise SystemExit("a 12-digit number is left in the results: nothing is written")
    return json.loads(s)


def run(aws, spec: dict, v: dict, user_arn: str, file_only: bool = False, only=None) -> list[dict]:
    out = []
    for case in spec["cases"]:
        if only and case["id"] not in only:
            continue
        if file_only and not case.get("custom"):
            case = dict(case, custom=["policy_launcher.json"])
        got, by = decision(simulate(aws, spec, case, v, user_arn))
        out.append({"id": case["id"], "group": case["group"], "want": case["want"], "got": got,
                    "as_wanted": got == case["want"], "why": case["why"], "by_resource": by})
    return out


def main(argv=None, aws=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--profile", required=True, help="Nick's own sign-in: not the launcher's, not root")
    ap.add_argument("--bucket", help="else the local file's")
    ap.add_argument("--region", default="us-east-1")
    ap.add_argument("--aws", default="aws", help="the aws command, where it is not on the PATH")
    ap.add_argument("--out", default=os.path.join(L.REPO, "validation", "logs",
                                                  f"launch_0161_policy_sim_{datetime.date.today()}.json"))
    ap.add_argument("--file-only", action="store_true", help="the launcher's policy file alone, not the account's user")
    ap.add_argument("--only", help="the case ids to run, comma-separated")
    a = ap.parse_args(argv)
    only = [x.strip() for x in a.only.split(",") if x.strip()] if a.only else None
    unknown = sorted(set(only or []) - {c["id"] for c in load_cases()["cases"]})
    if unknown:
        print("refused: no such case: " + ", ".join(unknown))
        return 2
    bucket = a.bucket or local_bucket()
    if not bucket:
        print("refused: no bucket (give --bucket, or write it in validation/pod/launch_0161.local.json)")
        return 2
    if aws is None:
        aws = Aws(a.profile, a.region, run=lambda cmd, **k: subprocess.run([a.aws, *cmd[1:]], **k))
    who = aws.call("sts", "get-caller-identity")
    if str(who.get("Arn", "")).endswith(":root"):
        print("refused: the profile signs in as the account's root; 5b runs with Nick's own IAM sign-in")
        return 2
    spec, blocks = load_cases(), L.load_blocks()
    v = SETUP.values(aws, {"region": a.region, "bucket": bucket}, blocks)
    if not all(v[f"lt_{k}"] for k in blocks["templates"]):
        print("refused: a template is not there (describe-launch-templates found none by its name)")
        return 2
    results = run(aws, spec, v, f"arn:aws:iam::{v['account']}:user/{v['launcher']}", a.file_only, only)
    groups = {}
    for r in results:
        g = groups.setdefault(r["group"], [0, 0])
        g[0], g[1] = g[0] + r["as_wanted"], g[1] + 1
    report = masked({"order": "0161", "test": "5b", "on": "policy_launcher.json alone" if a.file_only else
                     "the user in the account", "cases": len(results),
                     "as_wanted": sum(r["as_wanted"] for r in results), "by_group": groups,
                     "not_as_wanted": [r["id"] for r in results if not r["as_wanted"]], "results": results}, v)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=1)
        f.write("\n")
    print(json.dumps({k: report[k] for k in ("on", "cases", "as_wanted", "by_group", "not_as_wanted")}))
    return 0 if report["as_wanted"] == report["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
