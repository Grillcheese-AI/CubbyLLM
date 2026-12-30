"""Order 0140, step 1 (one door): every route that answers a user goes through the harness when one is mounted.

Static: every call in cubby_serve/ that answers a user (the ask loop, a brain's or the harness's turn, a coach's line,
the board's and the Lab's paths) is either inside ``doors.through(...)`` or at a call site named below with why; every
path POST answers is named. A new door added unwrapped fails here.
Dynamic: on a booted harness (test_harness's fake brain), the board's chat (its ask and talk branches), POST /ask, the
coach and the Lab each make one turn with a frame, a budget and a ledger row naming the door; the loop runs inside
the frame. With no harness mounted, each path runs as before: nothing framed, the board senses and routes itself.
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import pathlib
from types import SimpleNamespace

from cubby_serve import doors, post
from cubby_serve.harness import current_frame

ROOT = pathlib.Path(__file__).resolve().parents[2]
ANS_ATTR = {"ask", "turn", "say", "chat_turn"}                      # a call by these names may answer a user
ANS_NAME = {"_turn", "_board_rec", "_board_turn", "_board_door", "_ask_rec"}
NOT_ANSWERING = {"client"}                                           # the board's store client: `client.ask({"op": ...})`

# (file, enclosing function, callee) -> why it may answer outside doors.through
ALLOWED = {
    ("cubby_serve/doors.py", "through", "harness.turn"): "the door itself",
    ("cubby_serve/post.py", "_handle", "_board_turn"): "the board's chat: _board_door inside",
    ("cubby_serve/post.py", "_handle", "_turn"): "POST /turn: the harness's own turn inside (door 'turn')",
    ("cubby_serve/post.py", "_handle", "rule_api.turn"): "roles (0067): runs _board_turn or _turn",
    ("cubby_serve/post.py", "_handle", "watch.chat_turn"): "the eye's line, made before its door; said through it",
    ("cubby_serve/post.py", "_board_turn", "_board_door"): "the board's door",
    ("cubby_serve/post.py", "_ask_rec", "loop.ask"): "the body of the 'ask' door",
    ("cubby_serve/post.py", "_board_rec", "link_turn.turn"): "the body of the 'board' and 'lab' doors",
    ("cubby_serve/post.py", "_board_rec", "premise.turn"): "the body of the 'board' and 'lab' doors",
    ("cubby_serve/post.py", "_board_rec", "claim_turn.turn"): "the body of the 'board' and 'lab' doors",
    ("cubby_serve/post.py", "_board_rec", "loop.ask"): "the body of the 'board' and 'lab' doors",
    ("cubby_serve/post.py", "_board_rec", "_turn"): "the body's talk branch (in the door's frame)",
    ("cubby_serve/post.py", "_turn", "harness.brain.turn"): "inside a door's frame",
    ("cubby_serve/post.py", "_turn", "harness.turn"): "the 'turn' door",
    ("cubby_serve/post.py", "_turn", "brain.turn"): "no harness mounted: as before",
    ("cubby_serve/lab.py", "turn", "_board_door"): "the 'lab' door",
    ("cubby_serve/link_turn.py", "turn", "A.say"): "the link's reply, inside the board's door body",
    ("cubby_serve/plugins.py", "on_question", "loader.ask"): "a plugin's world, read inside a door's turn",
    ("cubby_serve/build.py", "main", "serve.turn"): "the console stand-in at the owner's keyboard; not served",
    ("cubby_serve/harness.py", "_preflight_answer", "self.brain.turn"): "the harness's preflight",
    ("cubby_serve/harness_doors.py", "turn", "b.turn"): "the harness's routed brain",
    ("cubby_serve/harness_night.py", "night.answer", "view.turn"): "the harness's night gate pack",
    ("cubby_serve/harness_night.py", "replay", "self.brain.turn"): "the harness's audit replay",
    ("cubby_serve/harness_think.py", "attempt", "h.brain.turn"): "the harness's turn",
}
BODIES = {"_ask_rec", "_board_rec"}                                  # called only as a door's body (or as allowed above)
POST_PATHS = {"/board/chat/clear": None, "/board/plugins/": None, "/ask/feedback": None, "/watch": None,
              "/turn": "turn", "/ask": "ask", "/pac/say": "pac", "/rules/": None}   # None: answers no one's question


def _sites():
    for f in sorted((ROOT / "cubby_serve").rglob("*.py")):
        rel = f.relative_to(ROOT).as_posix()
        stack, inside = [], [0]

        class V(ast.NodeVisitor):
            def visit_FunctionDef(self, n):
                stack.append(n.name)
                self.generic_visit(n)
                stack.pop()
            visit_AsyncFunctionDef = visit_FunctionDef

            def visit_Call(self, n):
                fn = n.func
                name = ast.unparse(fn)
                through = name in ("doors.through", "through")
                callee = None
                if isinstance(fn, ast.Attribute) and fn.attr in ANS_ATTR and ast.unparse(fn.value) not in NOT_ANSWERING:
                    callee = name
                elif isinstance(fn, ast.Name) and fn.id in ANS_NAME:
                    callee = fn.id
                if callee is not None:
                    yield_.append((rel, ".".join(stack) or "<module>", callee, inside[0] > 0, n.lineno))
                inside[0] += through
                self.generic_visit(n)
                inside[0] -= through
        yield_: list = []
        V().visit(ast.parse(f.read_text(encoding="utf-8")))
        yield from yield_


def test_every_call_that_answers_is_inside_a_door_or_named():
    bad = [f"{r}:{ln} {fn} -> {c}" for r, fn, c, inside, ln in _sites()
           if not inside and (r, fn, c) not in ALLOWED and not (r, fn.split(".")[0], c) in ALLOWED]
    assert not bad, "a call that answers a user outside cubby_serve.doors.through (wrap it, or name it in ALLOWED):\n" + "\n".join(bad)


def test_a_body_runs_only_as_a_doors_body():
    bad = [f"{r}:{ln} {fn} -> {c}" for r, fn, c, inside, ln in _sites()
           if c in BODIES and not inside and (r, fn, c) not in ALLOWED]
    assert not bad, bad


def test_every_path_post_answers_is_named():
    tree = ast.parse((ROOT / "cubby_serve/post.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_handle")   # handle_post's body (0172)
    paths = {c.value for c in ast.walk(fn) if isinstance(c, ast.Constant) and isinstance(c.value, str)
             and c.value.startswith("/") and len(c.value) > 1}
    assert {"/turn", "/ask", "/pac/say"} <= paths, "the routes moved: read them where post.py dispatches"
    assert paths <= set(POST_PATHS) | {"/lab"}, sorted(paths - set(POST_PATHS))
    assert {d for d in POST_PATHS.values() if d} <= set(doors.DOORS)


# ── dynamic: a booted harness ──────────────────────────────────────────────
def _make(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("_t_harness_0140", ROOT / "tests/serve/test_harness.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    h, led, reg, _ = m.make(tmp_path, monkeypatch)
    h.boot()
    return h, led


class Loop:
    def __init__(self, answer="1683"):
        self.answer, self.frames = answer, []

    def ask(self, text, **kw):
        self.frames.append(current_frame())
        return {"question": text, "answer": self.answer, "verified": self.answer is not None,
                "reason": None if self.answer else "plan_does_not_cover_question"}


class Handler:
    def __init__(self, path, body):
        raw = json.dumps(body).encode("utf-8")
        self.path, self.headers, self.rfile, self.sent = path, {"Content-Length": str(len(raw))}, io.BytesIO(raw), []

    def _send(self, code, out):
        self.sent.append((code, out))

    def _who(self):
        return "audit"


def _row(led, rec):
    return json.loads(led.get(rec["ledger"])["program"])


def _brain(h, loop):
    return SimpleNamespace(harness=h, ask_loop=loop, chat=None, route=h.brain.route, sense=lambda t: None,
                           pac_live=SimpleNamespace(say=lambda t: {"reply": "Go left."}))


def test_the_boards_ask_runs_in_a_task_frame_with_a_row_naming_the_door(tmp_path, monkeypatch):
    h, led = _make(tmp_path, monkeypatch)
    loop = Loop()
    rec = post._board_turn(None, _brain(h, loop), "when was x?", {})
    assert loop.frames and loop.frames[0] is not None and loop.frames[0].kind == "task"
    row = _row(led, rec)
    assert row["door"] == "board" and row["status"] == "answered" and rec["status"] == "answered" and rec["answer"] == "1683"
    refused = post._board_turn(None, _brain(h, Loop(answer=None)), "when was y?", {})
    assert _row(led, refused)["status"] == "refused" and refused["status"] == "refused"


def test_the_boards_talk_turn_runs_in_its_frame(tmp_path, monkeypatch):
    h, led = _make(tmp_path, monkeypatch)
    rec = post._board_turn(None, _brain(h, Loop()), "hello", {})
    row = _row(led, rec)
    assert rec["reply"] == "Hi." and row["door"] == "board" and row["kind"] == "chat" and row["status"] == "answered"


def test_post_ask_the_coach_and_the_lab_each_make_a_row(tmp_path, monkeypatch):
    h, led = _make(tmp_path, monkeypatch)
    loop = Loop()
    b = _brain(h, loop)
    hd = Handler("/ask", {"text": "when was x"})          # no "?": the thalamus would say talk; /ask is the loop by name
    post.handle_post(hd, b)
    code, rec = hd.sent[-1]
    assert code == 200 and loop.frames[-1] is not None and loop.frames[-1].kind == "task"
    assert _row(led, rec)["door"] == "ask" and _row(led, rec)["route"] == doors.ASK_ROUTE
    hd = Handler("/pac/say", {"text": "where now?"})
    post.handle_post(hd, b)
    assert _row(led, hd.sent[-1][1])["door"] == "pac"
    from cubby_serve import lab
    out = lab.turn(None, b, "when was x?", {})
    assert _row(led, out["rec"])["door"] == "lab"


def test_with_no_harness_each_path_runs_as_before(monkeypatch):
    loop, seen = Loop(), []
    b = SimpleNamespace(ask_loop=loop, chat=None, sense=lambda t: seen.append(("sense", t)),
                        route=lambda t: seen.append(("route", t)) or {"cortex": "reasoning"})
    rec = post._board_turn(None, b, "when was x?", {})
    assert seen == [("sense", "when was x?"), ("route", "when was x?")] and loop.frames == [None]
    assert "ledger" not in rec and "turn_id" not in rec and rec["answer"] == "1683" and rec["kind"] == "ask"
    hd = Handler("/ask", {"text": "when was x?"})
    post.handle_post(hd, SimpleNamespace(ask_loop=loop, chat=None))
    assert hd.sent[-1][1] == {"question": "when was x?", "answer": "1683", "verified": True, "reason": None}
    assert loop.frames == [None, None]


def test_a_door_must_be_named():
    try:
        doors.through(SimpleNamespace(harness=None), "side-door", "hi", lambda fr: {})
    except KeyError as e:
        assert "DOORS" in str(e)
    else:
        raise AssertionError("an unnamed door ran")


def test_the_loops_resident_vm_is_charged_to_the_turn(tmp_path, monkeypatch):
    """The ask loop's VM is a resident session (``CubelangSession.run``): behind the harness its runs are the turn's
    (``vm.session``: vm_runs spent, the request's budget set by the harness); outside a turn it runs untouched."""
    import cubbyllm.bridges.cubelang_client as cc
    from cubby_serve.harness_doors import install_session_door, uninstall_vm_door
    budgets = []

    def fake_run(self, program_source, fn="solve", args=None, answers=None, knowledge_path=None, branch=None, budget=None):
        budgets.append(budget)
        return {"ok": True, "result": "1683"}
    monkeypatch.setattr(cc.CubelangSession, "run", fake_run)
    h, led = _make(tmp_path, monkeypatch)
    install_session_door(h)
    try:
        session = object.__new__(cc.CubelangSession)

        class VMLoop(Loop):
            def ask(self, text, **kw):
                session.run("program P {}", fn="solve")
                return super().ask(text, **kw)
        rec = post._board_turn(None, _brain(h, VMLoop()), "when was x?", {})
        assert _row(led, rec)["budget"]["spent"].get("vm_runs") == 1 and budgets[-1] is not None
        session.run("program P {}")
        assert budgets[-1] is None
    finally:
        uninstall_vm_door()
