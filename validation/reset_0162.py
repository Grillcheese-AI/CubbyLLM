"""validation/reset_0162.py -- order 0162, item 6: the brain back at its boot mark between "first ask" rows (Cowork,
2026-12-25 21:46 and 22:03: each first-ask row is asked on a store that holds no statement of its property; an undo to
the boot mark, in `validation/` only, proven three ways before any set, its cost measured on the card).

A reboot costs about 33 s a row (the boot 32 s, 15 s of it the wiki world). `Mark(*roots)` instead walks what the
roots reach -- objects of cubbyllm / cubby_serve classes (attributes and slots; their classes' data), the dicts, lists,
sets, deques and arrays inside them, small numpy arrays, thread-locals, the closure cells and defaults of their
functions, and the module-level state of those packages, context variables included -- and keeps a shallow copy of
each mutable thing. `undo()` puts each back in place: the same objects, their contents as at the mark, an attribute
added since removed. It returns what had changed, by owner and field. Frozen dataclasses of plain fields (a Triple)
hold nothing to put back. Other libraries' objects (the seat's weights, the tokenizer, locks, pipes) are not walked:
they are the same objects after the undo.

Kept as they stand (`KEEP`): what a boot reads from disk again (the source's links and choices), so the undo gives
what a reboot would. Nothing on disk is undone: the history file keeps every row, and the source's response cache
stays (the set's meta says so: a first ask's source answers may come from that cache).

`census(*roots)` -> a Counter of (kind, size) over everything the walk reaches: proof (b) compares it at the mark and
after the undo. `path(rec)` -> a turn's record without what the clock or a global counter sets: proof (c).
Wired: STANDALONE (validation: bench_0162's first-ask rows; proof_reset_0162).
"""
from __future__ import annotations

import array
import collections
import contextvars
import dataclasses
import functools
import sys
import threading
import time
import types

__wiring__ = "STANDALONE"

OWN = ("cubbyllm", "cubby_serve")
KEEP = {("WikidataSource", "links"), ("WikidataSource", "_links_dirty"), ("WikidataSource", "choices")}
# left out: the board's view cache, rebuilt every 5 s by its own thread (`board.api.start_refresh`, the served
# preset's --board) and read only by the board's GET handlers, never by a turn
OUT = {("cubby_serve.board.api", "_cache"), ("cubby_serve.board.api", "_refreshing")}
NP_MAX = 1 << 16                    # a numpy array up to this many items is state (a mood); bigger is a table
SCALAR = (str, bytes, int, float, bool, complex, type(None), range)
PLAIN = {"str", "int", "float", "bool", "str | None", "int | None", "float | None"}
_MISS = object()
_PLAIN_FROZEN: dict = {}


def _own(o) -> bool:
    m = o.__name__ if isinstance(o, types.ModuleType) else o.__module__ if isinstance(o, type) else \
        getattr(type(o), "__module__", "") or ""                 # a class is its own module's, not builtins'
    return m.split(".")[0] in OWN


def _plain_frozen(o) -> bool:
    t = type(o)
    if t not in _PLAIN_FROZEN:
        p = getattr(t, "__dataclass_params__", None)
        _PLAIN_FROZEN[t] = bool(p and p.frozen and all(f.type in (str, int, float, bool) or str(f.type) in PLAIN
                                                        for f in dataclasses.fields(t)))
    return _PLAIN_FROZEN[t]


def _inert(v) -> bool:
    """Nothing in it to put back: a scalar, a frozen dataclass of plain fields, a short tuple of those."""
    if isinstance(v, SCALAR):
        return True
    if type(v) is tuple and len(v) <= 4:
        return all(isinstance(x, SCALAR) or _plain_frozen(x) for x in v)
    return _plain_frozen(v)


def _data(o) -> dict:
    """A module's or an own class's data: what the undo puts back, and what it takes away when it came later."""
    if isinstance(o, types.ModuleType):
        return {k: v for k, v in vars(o).items() if not k.startswith("__") and (o.__name__, k) not in OUT
                and not isinstance(v, (types.ModuleType, type, types.FunctionType, types.BuiltinFunctionType))}
    return {k: v for k, v in vars(o).items() if not k.startswith("__") and not isinstance(
        v, (types.FunctionType, staticmethod, classmethod, property, type))}


def _slots(t) -> list:
    return [s for c in t.__mro__ for s in getattr(c, "__slots__", ()) if s not in ("__dict__", "__weakref__")]


def _walk(roots, modules: bool, save: bool, seen: set | None = None):
    """(items, census): items = [(kind, obj, saved, label)] to put back; census = Counter((kind, size)). `seen`
    shared: what an earlier walk took is not taken again."""
    np = sys.modules.get("numpy")
    items, census, seen = [], collections.Counter(), set() if seen is None else seen
    todo = [(r, type(r).__name__) for r in roots]
    if modules:
        todo += [(m, n) for n, m in sorted(sys.modules.items()) if m is not None and n.split(".")[0] in OWN]
    while todo:
        o, label = todo.pop()
        if id(o) in seen or isinstance(o, SCALAR):
            continue
        seen.add(id(o))

        def add(kind, saved, n):
            census[(kind, n)] += 1
            if save:
                items.append((kind, o, saved, label))
        t = type(o)
        if isinstance(o, types.ModuleType):
            data = _data(o)
            add("module " + o.__name__, data if save else None, len(data))
            for k, v in data.items():
                if isinstance(v, contextvars.ContextVar):
                    add("contextvar", (v, v.get(_MISS)) if save else None, 1)
                else:
                    todo.append((v, f"{o.__name__}.{k}"))
            todo += [(v, f"{o.__name__}.{k}") for k, v in vars(o).items() if isinstance(v, (type, types.FunctionType))
                     and getattr(v, "__module__", "") == o.__name__]
        elif isinstance(o, dict):
            add("dict", list(o.items()) if save else None, len(o))
            lab = label + "[]"                             # one label a container, not one an item
            todo += [(v, lab) for v in o.values() if not _inert(v)]
        elif isinstance(o, list):
            add("list", list(o) if save else None, len(o))
            lab = label + "[]"
            todo += [(v, lab) for v in o if not _inert(v)]
        elif isinstance(o, (set, collections.deque)):
            add("set" if isinstance(o, set) else "deque", list(o) if save else None, len(o))
            if isinstance(o, collections.deque):
                lab = label + "[]"
                todo += [(v, lab) for v in o if not _inert(v)]
        elif isinstance(o, array.array):
            add("array", array.array(o.typecode, o) if save else None, len(o))
        elif isinstance(o, (tuple, frozenset)):
            todo += [(v, label) for v in o if not isinstance(v, SCALAR)]
        elif np is not None and isinstance(o, np.ndarray):
            if o.size <= NP_MAX and o.flags.writeable and o.dtype != object:
                add("ndarray", o.copy() if save else None, int(o.size))
        elif isinstance(o, type):
            if _own(o):
                data = _data(o)
                add("class", data if save else None, len(data))
                todo += [(v, f"{o.__name__}.{k}") for k, v in data.items()]
        elif isinstance(o, types.FunctionType):
            if (o.__module__ or "").split(".")[0] in OWN:
                for i, c in enumerate(o.__closure__ or ()):
                    try:
                        v = c.cell_contents
                    except ValueError:
                        continue
                    add("cell", (c, v) if save else None, 1)
                    todo.append((v, f"{o.__qualname__}.<cell {i}>"))
                todo += [(v, o.__qualname__ + ".<default>") for v in (o.__defaults__ or ())]
                todo += [(v, o.__qualname__ + ".<default>") for v in (o.__kwdefaults__ or {}).values()]
        elif isinstance(o, types.MethodType):
            todo += [(o.__self__, label), (o.__func__, label)]
        elif isinstance(o, functools.partial):
            todo += [(o.func, label)] + [(v, label) for v in o.args] + [(v, label) for v in o.keywords.values()]
        elif _plain_frozen(o):
            continue
        elif _own(o) or isinstance(o, (types.SimpleNamespace, threading.local)):
            name = t.__name__
            if hasattr(o, "__dict__"):
                d = vars(o)
                add("attrs", (dict(d), [k for k in d if (name, k) in KEEP]) if save else None, len(d))
                todo += [(v, f"{name}.{k}") for k, v in d.items() if (name, k) not in KEEP]
            sl = {s: getattr(o, s, _MISS) for s in _slots(t)}
            if sl:
                add("slots", sl if save else None, len(sl))
                todo += [(v, f"{name}.{s}") for s, v in sl.items() if v is not _MISS]
            if _own(o):
                todo.append((t, name))
    return items, census


def census(*roots, modules: bool = True) -> collections.Counter:
    return _walk(roots, modules, save=False)[1]


def _size(kind, o) -> int:
    return len(vars(o)) if kind == "attrs" else int(o.size) if kind == "ndarray" else len(o) if hasattr(o, "__len__") else 1


class _Watch:
    """A finder ahead of the others: a cubbyllm / cubby_serve module first imported after the mark is walked the
    moment it has run, so the undo takes it back to what a fresh boot has on its first import."""

    def __init__(self, mark) -> None:
        self.mark = mark

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] not in OWN:
            return None
        for f in sys.meta_path:
            if f is self or not hasattr(f, "find_spec"):
                continue
            spec = f.find_spec(name, path, target)
            if spec is not None:
                break
        else:
            return None
        loader = spec.loader
        if loader is not None and hasattr(loader, "exec_module"):
            run = loader.exec_module

            def exec_module(module):
                run(module)
                self.mark.adopt(module)
            loader.exec_module = exec_module                  # this load's loader only
        return spec


class Mark:
    """The brain as it stands at the mark, to come back to (`undo`); `seconds` the walk's cost; `close()` takes the
    import watch away (`adopted`: the modules first imported since the mark)."""

    def __init__(self, *roots, modules: bool = True) -> None:
        t0 = time.perf_counter()
        self.seen: set = set()
        self.adopted: list = []
        self._lock, self._pending = threading.RLock(), []     # another thread's import during the walk: after it
        self._watch = _Watch(self) if modules else None
        if self._watch is not None:
            sys.meta_path.insert(0, self._watch)              # first, so nothing imported during the walk is missed
        self.items, self.census = _walk(roots, modules, save=True, seen=self.seen)
        with self._lock:
            pending, self._pending = self._pending, None
            for m in pending:
                self.adopt(m)
        self.seconds = round(time.perf_counter() - t0, 3)

    def adopt(self, module) -> None:
        with self._lock:
            if self._pending is not None:
                self._pending.append(module)
                return
            items, cen = _walk([module], False, save=True, seen=self.seen)
            self.items += items; self.census += cen; self.adopted.append(module.__name__)

    def close(self) -> None:
        if self._watch is not None and self._watch in sys.meta_path:
            sys.meta_path.remove(self._watch)

    def undo(self) -> dict:
        """Everything back as at the mark. -> {"seconds", "changed": {label: n containers whose size had moved}}."""
        with self._lock:
            return self._undo()

    def _undo(self) -> dict:
        t0, changed = time.perf_counter(), collections.Counter()
        for kind, o, saved, label in self.items:
            if kind.startswith("module") or kind == "class":
                for k in _data(o).keys() - saved.keys():      # first set after the mark: a fresh boot has none
                    delattr(o, k); changed[label + "." + k] += 1
                for k, v in saved.items():
                    if vars(o).get(k, _MISS) is not v:
                        setattr(o, k, v); changed[label + "." + k] += 1
                continue
            if kind == "contextvar":
                cv, v = saved
                if v is not _MISS and cv.get(_MISS) is not v:
                    cv.set(v)
                continue
            if kind == "cell":
                c, v = saved
                if c.cell_contents is not v:
                    c.cell_contents = v; changed[label] += 1
                continue
            if kind == "slots":
                for s, v in saved.items():
                    if v is _MISS:
                        if hasattr(o, s):
                            delattr(o, s)
                    elif getattr(o, s, _MISS) is not v:
                        setattr(o, s, v); changed[label + "." + s] += 1
                continue
            n = saved[0] if kind == "attrs" else saved
            if _size(kind, o) != (len(n) if kind != "ndarray" else n.size):
                changed[label] += 1
            if kind == "attrs":
                d, keep = vars(o), saved[1]
                now = {k: d[k] for k in keep if k in d}
                d.clear(); d.update(saved[0]); d.update(now)
            elif kind == "dict":
                o.clear(); o.update(saved)
            elif kind == "list":
                o[:] = saved
            elif kind == "set":
                o.clear(); o.update(saved)
            elif kind == "deque":
                o.clear(); o.extend(saved)
            elif kind == "array":
                o[:] = saved
            elif kind == "ndarray":
                o[...] = saved
        return {"seconds": round(time.perf_counter() - t0, 3), "changed": dict(changed.most_common())}


VOLATILE = {"ts", "id", "hash", "wall_s", "fetched_at", "ms"}


def path(rec: dict) -> dict:
    """The turn's record without what the clock or a global counter sets; the graph's nodes in order, its edges by
    position."""
    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if k not in VOLATILE}
        if isinstance(x, (list, tuple)):
            return [strip(v) for v in x]
        return x
    out = strip({k: v for k, v in rec.items() if k != "graph"})
    g = rec.get("graph") or {}
    pos = {n.get("id"): i for i, n in enumerate(g.get("nodes") or [])}
    out["graph"] = {"nodes": strip(g.get("nodes") or []),
                    "edges": sorted((pos.get(e.get("from", e.get("src"))), pos.get(e.get("to", e.get("dst"))),
                                     e.get("kind")) for e in g.get("edges") or [] if isinstance(e, dict))}
    return out
