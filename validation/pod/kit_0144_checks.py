"""kit_0144_checks -- the rented session's three guards (order 0144): the build check, the clock's stop, the budget.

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


def build_failures(info: dict) -> list[str]:
    """What is wrong with the box, in words; empty when the session may build anything."""
    bad = []
    if _ver(info.get("driver"))[0] < MIN_DRIVER:
        bad.append(f"driver {info.get('driver')} is under R{MIN_DRIVER} (Blackwell needs R{MIN_DRIVER} or higher)")
    if _ver(info.get("cuda")) < MIN_CUDA:
        bad.append(f"torch {info.get('torch')} is built for CUDA {info.get('cuda')}; a CUDA "
                   f"{MIN_CUDA[0]}.{MIN_CUDA[1]} build or later is needed (the cu128 wheels)")
    if tuple(info.get("capability") or ()) != CAPABILITY:
        bad.append(f"the card's compute capability is {info.get('capability')}, not {CAPABILITY[0]}.{CAPABILITY[1]}")
    if "sm_120" not in (info.get("arch_list") or []):
        bad.append(f"this torch names no sm_120 among its architectures ({info.get('arch_list')})")
    if float(info.get("gib") or 0) < MIN_GIB:
        bad.append(f"the card has {info.get('gib')} GiB, under {MIN_GIB:g}")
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


def main(argv=None) -> int:
    """``build``: the box's build and what is wrong with it (the launch sheet's first line on the box);
    ``budget <ceiling> <dir>``: the budget's two files and its command, for Nick (at home)."""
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
    print(main.__doc__)
    return 2


__all__ = ["ALARMS", "Clock", "boot", "budget_files", "build_failures", "build_info", "main", "schedule_os_stop"]

if __name__ == "__main__":
    raise SystemExit(main())
