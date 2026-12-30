"""Order 0172, item 0: every write a turn can make is placed (`cubby_serve.session_places`). Three scans of the code
fail on a write that is not placed, and on a place that the code no longer writes:
- what is written on the chat or the brain (as ``self`` in their classes, or as ``chat``, ``brain``, ``self.chat``,
  ``brain.chat``, ``self.brain``, ``h.brain``), by any module in ``cubbyllm/`` and ``cubby_serve/``;
- what the objects a served brain holds write on themselves outside ``__init__``: the classes on `HELD_CLASSES`,
  every class the booted brain's object graph holds (`validation/graph_0172.py`'s walks of the served brain, committed
  as ``validation/logs/graph0172_*.json``, with their bases; and the brain built here), and every class defined under
  ``cubbyllm/sources/`` and ``cubby_serve/sources/`` (order 0172 reopened: a list alone missed the sources);
- module-level state a function writes (a ``global`` rebound, or a module-level container changed).
The live check: turns on a brain built on the CPU, with the session flags on, change only placed attributes, and
none placed ``boot``. A write the scans cannot see (an alias of the chat under another name) is what the live check
is for; a path the live check does not run is what the scans are for."""
from __future__ import annotations

import ast
import collections
import json
import pathlib
import sys

import pytest

from cubby_serve import api_sessions as A
from cubby_serve import session_places as P

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHAT_CLASSES = {"ChatState", "CubbyChat"}
BRAIN_CLASSES = {"CubbyBrain", "BrainRoute", "ReasoningCortex", "MemoryCortex"}
CHAT_NAMES = {"chat", "self.chat", "brain.chat", "self.brain.chat", "h.brain.chat"}
BRAIN_NAMES = {"brain", "self.brain", "h.brain"}
LOOP_NAMES = {"loop", "brain.ask_loop", "self.ask_loop", "h.brain.ask_loop"}   # the ask loop, written from outside it
GRAPHS = sorted((ROOT / "validation" / "logs").glob("graph0172*_*.json"))
SOURCE_DIRS = ("cubbyllm/sources/", "cubby_serve/sources/")
MUT = {"append", "extend", "update", "add", "setdefault", "pop", "popitem", "clear", "insert", "remove", "discard",
       "sort", "reverse", "appendleft", "move_to_end"}


def _files():
    return sorted(list(ROOT.glob("cubbyllm/**/*.py")) + list(ROOT.glob("cubby_serve/**/*.py")))


def _dotted(n):
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        d = _dotted(n.value)
        return f"{d}.{n.attr}" if d else None
    return None


def _writes(fn):
    """(receiver, attribute) for each write in `fn`'s body: an assignment, augmented or deleted, a subscript or a
    ``__dict__`` key set, ``setattr``, or a mutating call on the attribute."""
    for s in ast.walk(fn):
        targets = (s.targets if isinstance(s, (ast.Assign, ast.Delete)) else
                   [s.target] if isinstance(s, (ast.AugAssign, ast.AnnAssign)) else [])
        for t in targets:
            for e in (t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t]):
                if isinstance(e, ast.Subscript) and isinstance(e.value, ast.Attribute):
                    v = e.value
                    if v.attr == "__dict__" and isinstance(e.slice, ast.Constant):
                        yield _dotted(v.value), e.slice.value
                    else:
                        yield _dotted(v.value), v.attr
                elif isinstance(e, ast.Attribute):
                    yield _dotted(e.value), e.attr
        if isinstance(s, ast.Call):
            f = s.func
            if isinstance(f, ast.Name) and f.id in ("setattr", "delattr") and len(s.args) >= 2 \
                    and isinstance(s.args[1], ast.Constant):
                yield _dotted(s.args[0]), s.args[1].value
            elif isinstance(f, ast.Attribute) and f.attr in MUT and isinstance(f.value, ast.Attribute):
                v = f.value
                if v.attr == "__dict__" and s.args and isinstance(s.args[0], ast.Constant):
                    yield _dotted(v.value), s.args[0].value
                else:
                    yield _dotted(v.value), v.attr


def _functions(tree):
    """(class name or None, function) for every function, nested ones under their outermost class."""
    def walk(node, cls):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, ast.ClassDef):
                yield from walk(c, c.name)
            elif isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                yield cls, c
            else:
                yield from walk(c, cls)
    yield from walk(tree, None)


def scan_chat_brain() -> dict:
    found = collections.defaultdict(set)
    for p in _files():
        rel = p.relative_to(ROOT).as_posix()
        for cls, fn in _functions(ast.parse(p.read_text(encoding="utf-8"))):
            for recv, attr in _writes(fn):
                kind = ("chat" if recv in CHAT_NAMES or (recv == "self" and cls in CHAT_CLASSES) else
                        "brain" if recv in BRAIN_NAMES or (recv == "self" and cls in BRAIN_CLASSES) else
                        "loop" if recv in LOOP_NAMES and cls not in set(P.HELD_CLASSES) else None)
                if kind and isinstance(attr, str):
                    found[(kind, attr)].add(f"{rel}:{fn.lineno}")
    return found


def graph_classes() -> set:
    """The classes the booted brain held, by the committed walks of its object graph, with their bases."""
    names = set()
    for g in GRAPHS:
        for v in json.loads(g.read_text(encoding="utf-8"))["classes"].values():
            names |= {x.rsplit(".", 1)[-1] for x in (v["name"], *v["mro"])}
    return names


def scan_held(extra=()) -> dict:
    found = collections.defaultdict(set)
    want = set(P.HELD_CLASSES) | ((graph_classes() | set(extra)) - CHAT_CLASSES - BRAIN_CLASSES)
    for p in _files():
        rel = p.relative_to(ROOT).as_posix()
        for cls, fn in _functions(ast.parse(p.read_text(encoding="utf-8"))):
            if cls and (cls in want or rel.startswith(SOURCE_DIRS)) and fn.name != "__init__":
                for recv, attr in _writes(fn):
                    if recv == "self":
                        found[f"{cls}.{attr}"].add(f"{rel}:{fn.lineno}")
    return found


def scan_module() -> dict:
    found = collections.defaultdict(set)
    for p in _files():
        rel = p.relative_to(ROOT).as_posix()
        tree = ast.parse(p.read_text(encoding="utf-8"))
        names = {t.id for n in tree.body for t in (n.targets if isinstance(n, ast.Assign) else
                 [n.target] if isinstance(n, ast.AnnAssign) else []) if isinstance(t, ast.Name)}
        for _cls, fn in _functions(tree):
            gl = {g for s in ast.walk(fn) if isinstance(s, ast.Global) for g in s.names}
            own = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
            for s in ast.walk(fn):
                for t in (s.targets if isinstance(s, ast.Assign) else [s.target] if isinstance(s, ast.AugAssign) else []):
                    if isinstance(t, ast.Name) and t.id in gl:
                        found[f"{rel}:{t.id}"].add(f"{rel}:{s.lineno}")
                    elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id in names - own:
                        found[f"{rel}:{t.value.id}"].add(f"{rel}:{s.lineno}")
                if isinstance(s, ast.Call) and isinstance(s.func, ast.Attribute) and s.func.attr in MUT \
                        and isinstance(s.func.value, ast.Name) and s.func.value.id in names - own:
                    found[f"{rel}:{s.func.value.id}"].add(f"{rel}:{s.lineno}")
    return found


def _check(found: dict, table: dict, what: str) -> None:
    missing = {k: sorted(v)[:3] for k, v in found.items() if k not in table}
    stale = sorted(set(table) - set(found))
    assert not missing, f"{what}: written, not placed in session_places: {missing}"
    assert not stale, f"{what}: placed, but the code no longer writes them: {stale}"


def test_every_write_on_the_chat_and_the_brain_is_placed():
    found = scan_chat_brain()
    _check({a: w for (k, a), w in found.items() if k == "chat"}, P.CHAT, "the chat")
    _check({a: w for (k, a), w in found.items() if k == "brain"}, P.BRAIN, "the brain")


def test_every_write_the_brains_objects_make_on_themselves_is_placed():
    found = scan_held()
    for (k, a), w in scan_chat_brain().items():                          # and the ask loop, written from outside
        if k == "loop":
            found[f"AskLoop.{a}"] |= w
    _check(found, P.HELD, "the objects a served brain holds")


def test_the_booted_brains_walks_are_committed_and_name_classes_the_code_has():
    """Order 0172 reopened: the scan reads what the served brain held when it booted, not a list."""
    assert GRAPHS, "walk the served brain: python validation/graph_0172.py --out validation/logs/graph0172_<arm>_<date>.json"
    defined = {n.name for p in _files() for n in ast.walk(ast.parse(p.read_text(encoding="utf-8")))
               if isinstance(n, ast.ClassDef)}
    for g in GRAPHS:
        d = json.loads(g.read_text(encoding="utf-8"))
        assert d["meta"]["preset"] and d["meta"]["flags"].get("CB_API_ROLES") == "1" and len(d["classes"]) >= 20
        gone = sorted(v["name"] for v in d["classes"].values() if v["name"].rsplit(".", 1)[-1] not in defined)
        assert not gone, f"{g.name} names classes the code no longer has: walk the served brain again ({gone})"


def test_the_brain_built_here_holds_no_class_whose_writes_are_unplaced(monkeypatch):
    sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "tests" / "serve")]
    from graph_0172 import classes
    from test_session_places_live_0172 import build
    here = {v["name"].rsplit(".", 1)[-1] for v in classes(build(monkeypatch)).values()}
    found = scan_held(here)
    missing = {k: sorted(v)[:3] for k, v in found.items() if k not in P.HELD}
    assert not missing, f"written, not placed in session_places: {missing}"


def test_every_module_state_a_function_writes_is_placed():
    _check(scan_module(), P.MODULE, "module state")


def test_nothing_is_shared_by_mistake():
    """The order's kill: an attribute still shared by mistake after the fix."""
    for table in (P.CHAT, P.BRAIN, P.HELD, P.MODULE):
        assert not [k for k, (where, _) in table.items() if where == "mistaken"]


def test_the_conversation_and_the_mood_are_the_sessions_own():
    assert {k for k, v in P.CHAT.items() if v[0] == "conversation"} == set(A.CONVERSATION)
    assert {k for k, v in P.CHAT.items() if v[0] == "mood"} == set(A.MOOD)
    assert all(v[0] in P.PLACES and v[1] for t in (P.CHAT, P.BRAIN, P.HELD, P.MODULE) for v in t.values())
