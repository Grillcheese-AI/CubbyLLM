"""kit_0144_checks -- the rented session's three guards (order 0144): the build check, the clock's stop, the budget;
and the two home-side files for the bucket (the code archive, the lifecycle rule).

1. **The build check, first** (the outside review, item 1): the driver at R570 or higher, a torch built for CUDA 12.8
   or later that names compute capability 12.0 (``sm_120``), a card of at least 90 GiB, and one bf16 matmul run on it
   (a torch without Blackwell kernels fails there, not hours later). ``build_failures(info)`` is pure: the tests feed it
   records; ``build_info()`` reads the real box.
2. **The stop, by the clock, outside the trainer** (Cowork, 2026-12-24 16:48): the session's hours are the ceiling's
   dollars over the hourly price. The kit's own stop leaves ``reserve_h`` for the last upload; an OS shutdown is
   scheduled at the start as the hard stop, so a hung kit still ends the bill. The hours used are kept in the state,
   so a restarted box gets only what is left.
3. **The budget alarms** at 50, 80 and 100% of the ceiling: an account setting, so Nick creates them (``budget_files``
   writes the two JSON files and the one ``aws budgets`` line). Billing data lags hours behind: the alarms are the
   backstop, the clock is the stop.

Wired: WIRED (``kit_0144.py``).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time

__wiring__ = "WIRED"

MIN_DRIVER, MIN_CUDA, CAPABILITY, MIN_GIB = 570, (12, 8), (12, 0), 90.0
ALARMS = (50, 80, 100)
# The card a plan names (its "card"; none: the g7e's), and that card's lines. 0161's ruling 7 (Cowork, 2026-12-31 02:18):
# the g6e.2xlarge's L40S, Ada (8.9), 45 GiB as AWS lists it (torch reads a little under). A torch build need not name
# sm_89: a card runs the code built for its own major and a lower minor (sm_80, sm_86), so that is what is looked for.
CARDS = {"rtx_pro_6000": {"label": "an RTX PRO 6000", "capability": CAPABILITY, "min_gib": MIN_GIB,
                          "driver_why": "Blackwell needs R570 or higher"},
         "l40s": {"label": "an L40S", "capability": (8, 9), "min_gib": 44.0, "driver_why": "the kit's line on every card"}}


def runs_on(arch: str, cap: tuple) -> bool:
    """Whether a torch build's ``sm_XY`` runs on a card of compute capability ``cap``: its major, a minor no higher."""
    m = re.fullmatch(r"sm_(\d+)", str(arch))
    return bool(m) and int(m.group(1)) // 10 == cap[0] and int(m.group(1)) % 10 <= cap[1]


def _ver(s) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(s or ""))[:2]) or (0,)


def build_info() -> dict:
    """The box as it is: the driver from nvidia-smi, the torch build, the card, and one bf16 matmul on it."""
    info = {"driver": None, "torch": None, "cuda": None, "capability": None, "arch_list": [], "gib": 0.0, "name": None,
            "matmul": None}
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=driver_version,name", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        if out:
            info["driver"], info["name"] = (x.strip() for x in out[0].split(",", 1))
    except (OSError, subprocess.SubprocessError) as e:
        info["driver_error"] = f"{type(e).__name__}: {e}"
    import torch
    info["torch"], info["cuda"] = torch.__version__, torch.version.cuda
    if torch.cuda.is_available():
        info["capability"] = tuple(torch.cuda.get_device_capability(0))
        info["arch_list"] = list(torch.cuda.get_arch_list())
        p = torch.cuda.get_device_properties(0)
        info["gib"], info["name"] = round(p.total_memory / 2 ** 30, 1), info["name"] or p.name
        try:
            a = torch.randn(256, 256, device="cuda", dtype=torch.bfloat16)
            info["matmul"] = bool(torch.isfinite((a @ a).float()).all().item())
        except Exception as e:                       # noqa: BLE001 -- "no kernel image is available": the build lacks sm_120
            info["matmul"] = f"{type(e).__name__}: {e}"
    return info


def build_failures(info: dict, card: str | None = None) -> list[str]:
    """What is wrong with the box, in words, for the plan's card; empty when the session may build anything."""
    if (card or "rtx_pro_6000") not in CARDS:
        return [f"the plan names a card the kit has no lines for: {card} (it has {', '.join(CARDS)})"]
    want = CARDS[card or "rtx_pro_6000"]
    (major, minor), line = want["capability"], f" (the line for {want['label']})"
    archs = f"sm_{major}{minor}" if not minor else f"sm_{major}0 to sm_{major}{minor}"
    bad = []
    if _ver(info.get("driver"))[0] < MIN_DRIVER:
        bad.append(f"driver {info.get('driver')} is under R{MIN_DRIVER} ({want['driver_why']})")
    if _ver(info.get("cuda")) < MIN_CUDA:
        bad.append(f"torch {info.get('torch')} is built for CUDA {info.get('cuda')}; a CUDA "
                   f"{MIN_CUDA[0]}.{MIN_CUDA[1]} build or later is needed (the cu128 wheels)")
    if tuple(info.get("capability") or ()) != (major, minor):
        bad.append(f"the card's compute capability is {info.get('capability')}, not {major}.{minor}{line}")
    if not any(runs_on(a, (major, minor)) for a in info.get("arch_list") or []):
        bad.append(f"this torch names no {archs} among its architectures ({info.get('arch_list')}){line}")
    if float(info.get("gib") or 0) < want["min_gib"]:
        bad.append(f"the card has {info.get('gib')} GiB, under {want['min_gib']:g}{line}")
    if info.get("matmul") is not True:
        bad.append(f"a bf16 matmul on the card did not run: {info.get('matmul')}")
    return bad


def boot() -> tuple[str, float] | None:
    """This box's boot (its id, when): the bill starts at the launch, not at the kit's start. None off Linux."""
    try:
        bid = open("/proc/sys/kernel/random/boot_id", encoding="ascii").read().strip()
        up = float(open("/proc/uptime", encoding="ascii").read().split()[0])
    except (OSError, ValueError, IndexError):
        return None
    return bid, time.time() - up


class Clock:
    """The session's hours from the ceiling, kept in ``state['clock']`` across boxes. A box's hours count from its boot
    (the launch and the setup are billed too) and are exact however often the kit restarts on it; the hours of the
    boxes before it are what they had last written (``tick``, at least every few minutes from the watcher)."""

    def __init__(self, state: dict, ceiling_usd: float, usd_per_hour: float, reserve_h: float = 0.5,
                 booted: tuple[str, float] | None = None) -> None:
        c = state.setdefault("clock", {"used_h": 0.0})
        c.update(ceiling_usd=float(ceiling_usd), usd_per_hour=float(usd_per_hour), reserve_h=float(reserve_h))
        self.state, self.c = state, c
        booted = booted or boot()
        if booted is None:                           # (the smoke, the tests off Linux) from the kit's start
            self.used_before, self.t0 = float(c["used_h"]), time.time()
        else:
            if c.get("boot_id") != booted[0]:        # a new box: what the boxes before it used, then this one's
                c["boot_id"], c["used_before_box"] = booted[0], float(c["used_h"])
            self.used_before, self.t0 = float(c["used_before_box"]), booted[1]

    @property
    def hours(self) -> float:
        return self.c["ceiling_usd"] / self.c["usd_per_hour"]

    def used_h(self) -> float:
        return self.used_before + (time.time() - self.t0) / 3600

    def left_h(self) -> float:
        """Hours the kit may still train in: the ceiling's hours, less those used, less the reserve for the last upload."""
        return self.hours - self.used_h() - self.c["reserve_h"]

    def tick(self) -> None:
        self.c["used_h"] = round(self.used_h(), 4)

    def os_stop_minutes(self) -> int:
        """The hard stop: the hours left in the ceiling, whole minutes, the reserve included (it is the bill's end)."""
        return max(1, int((self.hours - self.used_h()) * 60))


def schedule_os_stop(minutes: int, dry: bool) -> list[str]:
    """``sudo shutdown -h +<minutes>``: the box stops even if the kit hangs. ``dry`` (the smoke, the tests) only says it."""
    cmd = ["sudo", "shutdown", "-h", f"+{int(minutes)}"]
    if not dry:
        subprocess.run(cmd, check=True, timeout=60)
    return cmd


def budget_files(ceiling_usd: float, out_dir: str, name: str = "cubby-0144") -> dict:
    """The budget and its three alarms for ``aws budgets create-budget``. The address is a placeholder Nick fills in;
    the account id is his. Filtered to spend before credits (RECORD_TYPE Credit and Refund left out): the docs show
    the shape, not those values, so the launch sheet checks the budget's actual after the first hour."""
    os.makedirs(out_dir, exist_ok=True)
    budget = {"BudgetName": name, "BudgetType": "COST", "TimeUnit": "MONTHLY",
              "BudgetLimit": {"Amount": f"{float(ceiling_usd):.2f}", "Unit": "USD"}, "Metrics": ["UnblendedCost"],
              "FilterExpression": {"Not": {"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Credit", "Refund"]}}}}
    alarms = [{"Notification": {"NotificationType": "ACTUAL", "ComparisonOperator": "GREATER_THAN", "Threshold": float(p),
                                "ThresholdType": "PERCENTAGE"},
               "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "<your address>"}]} for p in ALARMS]
    paths = {"budget": os.path.join(out_dir, "budget_0144.json"), "alarms": os.path.join(out_dir, "alarms_0144.json")}
    json.dump(budget, open(paths["budget"], "w", encoding="utf-8"), indent=1)
    json.dump(alarms, open(paths["alarms"], "w", encoding="utf-8"), indent=1)
    paths["command"] = ("aws budgets create-budget --account-id <account id> "
                        f"--budget file://{paths['budget']} --notifications-with-subscribers file://{paths['alarms']}")
    return paths


REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODE_LEFT_OUT = ("validation/logs",)   # 623 of the tree's 708 MB; nothing on the box reads them


def code_files(commit: str, out_dir: str, repo: str = REPO) -> dict:
    """The code for the box with no GitHub credential on it (Cowork, 2026-12-25 01:18): ``git archive`` of one
    commit, the logs left out, with its sha256. It goes to S3 under ``code/``, which the instance role already
    reads, so the box needs no account anywhere but its own role. The commit is resolved here and kept in the
    archive's header (``git get-tar-commit-id`` reads it back on the box)."""
    sha = subprocess.run(["git", "rev-parse", "--verify", f"{commit}^{{commit}}"], cwd=repo, capture_output=True,
                         text=True, check=True).stdout.strip()
    os.makedirs(out_dir, exist_ok=True)
    name = f"code-{sha[:12]}.tar.gz"
    path = os.path.join(out_dir, name)
    spec = ["."] + [f":(exclude){p}" for p in CODE_LEFT_OUT]
    subprocess.run(["git", "archive", "--format=tar.gz", "-o", os.path.abspath(path), sha, "--", *spec], cwd=repo,
                   check=True)
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    with open(path + ".sha256", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{h.hexdigest()}  {name}\n")                       # the format ``sha256sum -c`` reads
    return {"commit": sha, "archive": path, "sha256": h.hexdigest(), "bytes": os.path.getsize(path),
            "upload": f"aws s3 cp {path} s3://<bucket>/<prefix>/code/ && "
                      f"aws s3 cp {path}.sha256 s3://<bucket>/<prefix>/code/"}


def lifecycle_files(prefix: str, out_dir: str, days: int = 14) -> dict:
    """The bucket's backstop (Cowork, 2026-12-25 01:18): the session's inputs expire ``days`` after upload, and any
    upload left half done is aborted after a day. The weights are not expired: they leave S3 by hand, once they are
    home and their sha256 matches. ``put-bucket-lifecycle-configuration`` replaces the bucket's whole lifecycle, so
    a bucket that already has rules gets them merged in first (the sheet says how)."""
    prefix = prefix.strip("/")
    if not prefix or int(days) < 1:
        raise ValueError("a session prefix and a positive number of days")
    rules = {"Rules": [
        {"ID": f"{prefix}-inputs-expire", "Filter": {"Prefix": f"{prefix}/inputs/"}, "Status": "Enabled",
         "Expiration": {"Days": int(days)}},
        {"ID": f"{prefix}-abort-partial-uploads", "Filter": {"Prefix": f"{prefix}/"}, "Status": "Enabled",
         "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 1}}]}
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"lifecycle_{prefix}.json")
    json.dump(rules, open(path, "w", encoding="utf-8"), indent=1)
    return {"lifecycle": path, "rules": rules,
            "check": "aws s3api get-bucket-lifecycle-configuration --bucket <bucket>",
            "command": f"aws s3api put-bucket-lifecycle-configuration --bucket <bucket> --lifecycle-configuration "
                       f"file://{path}"}


def main(argv=None) -> int:
    """``build``: the box's build and what is wrong with it (the launch sheet's first line on the box);
    ``budget <ceiling> <dir>``: the budget's two files and its command, for Nick (at home);
    ``code <commit> <dir>``: the code archive and its sha256, for S3 (at home);
    ``lifecycle <prefix> <dir> [days]``: the bucket's lifecycle rule and its command (at home)."""
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["build"]:
        info = build_info()
        bad = build_failures(info)
        print(json.dumps(info, indent=1, default=str))
        print("\n".join(["the build check: PASSED"] if not bad else ["the build check: FAILED"] + [f"  - {b}" for b in bad]))
        return 1 if bad else 0
    if args[:1] == ["budget"] and len(args) == 3:
        paths = budget_files(float(args[1]), args[2])
        print(f"wrote {paths['budget']} and {paths['alarms']}; fill in the address, then:\n  {paths['command']}")
        return 0
    if args[:1] == ["code"] and len(args) == 3:
        c = code_files(args[1], args[2])
        print(f"wrote {c['archive']} ({c['bytes'] / 1e6:.1f} MB, commit {c['commit'][:12]}, sha256 {c['sha256'][:16]}..)"
              f"\nupload:\n  {c['upload']}")
        return 0
    if args[:1] == ["lifecycle"] and len(args) in (3, 4):
        lc = lifecycle_files(args[1], args[2], *(int(x) for x in args[3:]))
        print(f"wrote {lc['lifecycle']}; first see whether the bucket has rules already:\n  {lc['check']}\n"
              f"then (it replaces the bucket's whole lifecycle):\n  {lc['command']}")
        return 0
    print(main.__doc__)
    return 2


__all__ = ["ALARMS", "CODE_LEFT_OUT", "Clock", "boot", "budget_files", "build_failures", "build_info", "code_files",
           "lifecycle_files", "main", "schedule_os_stop"]

if __name__ == "__main__":
    raise SystemExit(main())
