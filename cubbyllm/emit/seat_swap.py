"""cubbyllm/emit/seat_swap.py -- the Lab's model swaps (order 0133): find the trunks a server runs, and put another
adapter on one of a trunk's seats without a restart.

A trunk (`seats_450m.Cubby450mTrunk`) keeps one base on the card and each seat's LoRA as host tensors, copied in
when the seat is used. Swapping a seat's adapter reloads only those tensors: the same checks as a plugin's role
(the base's LoRA layout, the base the adapter names), under the trunk's lock so no decode is running, and the old
directory back in place when a check refuses. The base itself is not swapped here (a restart with another preset).

Wired: WIRED (`cubby_serve/lab.py`).
"""
from __future__ import annotations

import json
import os

__wiring__ = "WIRED"

_WALK = ("emitter", "adapters", "inner", "trunk", "talk", "chat", "ask_loop")


def find_trunks(brain, depth: int = 5) -> list:
    """Every object reachable from ``brain`` through the seats' usual attributes that has ``adapter_dirs`` and
    ``generate`` (a trunk), each once."""
    found, seen = [], set()

    def walk(o, d):
        if o is None or id(o) in seen or d < 0:
            return
        seen.add(id(o))
        if hasattr(o, "adapter_dirs") and hasattr(o, "generate"):
            found.append(o)
            return
        if isinstance(o, dict):
            for v in o.values():
                walk(v, d - 1)
            return
        for a in _WALK:
            walk(getattr(o, a, None), d - 1)

    walk(brain, depth)
    return found


def describe(trunk) -> dict:
    """What the Lab shows of a trunk: its base, each seat's adapter (folder names), the seat in the projections."""
    from .seats_450m import short_name
    return {"name": getattr(trunk, "name", ""), "base": short_name(trunk.export_dir),
            "seats": {r: short_name(d) for r, d in trunk.adapter_dirs.items()},
            "active": getattr(trunk, "_role", None), "loaded": getattr(trunk, "_model", None) is not None,
            "swaps": getattr(trunk, "swaps", 0)}


def swap_role(trunk, role: str, adapter_dir: str) -> str:
    """Put ``adapter_dir`` on ``role``; returns the folder it replaced. Raises (and changes nothing) when the
    adapter's layout or base differs, or its files are missing."""
    from .seats_450m import check_base, short_name
    if role not in trunk.adapter_dirs:
        raise KeyError(f"no seat {role!r}; have {sorted(trunk.adapter_dirs)}")
    with trunk._lock:
        layout = trunk.layout()                              # read before the swap: the first seat may be this one
        old = trunk.adapter_dirs[role]
        trunk.adapter_dirs[role] = adapter_dir
        try:
            meta_p, tensors_p = trunk._adapter_files(role)
            meta = json.load(open(meta_p, encoding="utf-8"))
            if (int(meta["rank"]), float(meta["alpha"]), tuple(meta["targets"])) != layout:
                raise ValueError(f"{short_name(adapter_dir)} has another LoRA layout than the base's")
            check_base(meta, trunk.base_hash, short_name(trunk.export_dir), short_name(adapter_dir))
            if trunk._model is not None:
                from safetensors.numpy import load_file
                t = load_file(tensors_p)
                trunk._weights[role] = {p: (t[f"{p}.lora_A.weight"], t[f"{p}.lora_B.weight"]) for p in trunk._wrapped}
        except Exception:
            trunk.adapter_dirs[role] = old
            raise
        if trunk._role == role:
            trunk._role = None                               # stale in the projections: the next use() copies
        trunk.name = "cubby450m[" + ",".join(f"{r}={os.path.basename(os.path.normpath(d))}"
                                            for r, d in trunk.adapter_dirs.items()) + "]"
    return old


def scan_models(root: str, depth: int = 3) -> dict:
    """Base exports (``config.json`` + ``model.safetensors``) and adapters (``<kind>_lora.json``) under ``root``,
    named by their path under it, with sizes and the adapter's metadata."""
    exports, adapters = [], []
    root = os.path.abspath(root)
    for dirpath, dirs, files in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        if rel != "." and rel.count(os.sep) >= depth:
            dirs[:] = []
            continue
        name = rel.replace(os.sep, "/")
        if "config.json" in files and "model.safetensors" in files:
            mb = os.path.getsize(os.path.join(dirpath, "model.safetensors")) / 2 ** 20
            exports.append({"name": name, "mb": round(mb, 1)})
        for f in files:
            if f.endswith("_lora.json"):
                try:
                    meta = json.load(open(os.path.join(dirpath, f), encoding="utf-8"))
                except (OSError, ValueError):
                    meta = {}
                st = os.path.join(dirpath, f.replace(".json", ".safetensors"))
                adapters.append({"name": name, "kind": f[:-len("_lora.json")],
                                 "mb": round(os.path.getsize(st) / 2 ** 20, 1) if os.path.exists(st) else None,
                                 "rank": meta.get("rank"), "base": (meta.get("base") or meta.get("base_sha256") or "")[:12]})
    return {"exports": sorted(exports, key=lambda x: x["name"]), "adapters": sorted(adapters, key=lambda x: x["name"])}


__all__ = ["describe", "find_trunks", "scan_models", "swap_role"]
