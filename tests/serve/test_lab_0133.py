"""The Lab (order 0133): per-turn settings that stay in their turn, adapter swaps on a trunk, the models' scan, and the
/lab routes over a running server with a fake brain:
- off (no CB_LAB=1): /lab is answered as any unknown path, as before;
- on: the page (code, no data) to whoever asks; every /lab/api route to the owner (audit) only;
- a Lab turn runs under its settings, returns its own loop events (not another thread's), and is refused on bad
  settings; cubby-auth asks lab:use on /lab.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import types
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest  # noqa: E402

from cubbyllm.emit import overrides  # noqa: E402

TOKEN = "tok-lab"


# --- settings for one turn -------------------------------------------------------------------------------------------

def test_settings_hold_inside_the_scope_only():
    assert overrides.current("talk") == {}
    with overrides.scope({"*": {"temperature": 0.9}, "talk": {"top_k": 7}}):
        assert overrides.current("talk") == {"temperature": 0.9, "top_k": 7}
        assert overrides.current("programs") == {"temperature": 0.9}
    assert overrides.current("talk") == {}


def test_a_turn_on_another_thread_keeps_its_own_settings():
    seen, inside, release = {}, threading.Event(), threading.Event()

    def lab():
        with overrides.scope({"*": {"temperature": 0.9}}):
            inside.set()
            release.wait(5)
            seen["lab"] = overrides.current("talk")

    def board():
        inside.wait(5)
        seen["board"] = overrides.current("talk")
        release.set()

    ts = [threading.Thread(target=lab), threading.Thread(target=board)]
    [t.start() for t in ts]
    [t.join(5) for t in ts]
    assert seen == {"lab": {"temperature": 0.9}, "board": {}}


@pytest.mark.parametrize("bad", [{"chat": {"temperature": 1}}, {"*": {"temp": 1}}, {"*": {"temperature": 2.5}},
                                 {"talk": {"top_k": 0}}, {"*": {"max_new_tokens": 5000}}])
def test_bad_settings_are_refused_by_name(bad):
    with pytest.raises(ValueError):
        overrides.clean(bad)


# --- a trunk on temporary folders (the base is never loaded) ----------------------------------------------------------

def _adapter(d: Path, kind: str, rank=8, base_sha=None):
    d.mkdir(parents=True, exist_ok=True)
    meta = {"rank": rank, "alpha": 16.0, "targets": ["q_proj", "v_proj"]}
    if base_sha:
        meta["base_sha256"] = base_sha
    (d / f"{kind}_lora.json").write_text(json.dumps(meta))
    (d / f"{kind}_lora.safetensors").write_bytes(b"\0" * 2048)
    return d


@pytest.fixture()
def trunk(tmp_path):
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    export = tmp_path / "models" / "base450m"
    export.mkdir(parents=True)
    (export / "config.json").write_text("{}")
    (export / "model.safetensors").write_bytes(b"base" * 100)
    tok = tmp_path / "tokenizer.json"
    tok.write_text("{}")
    a = _adapter(tmp_path / "models" / "talk_a", "talk")
    _adapter(tmp_path / "models" / "talk_b", "talk")
    p = _adapter(tmp_path / "models" / "programs_a", "emitter")
    return Cubby450mTrunk(str(export), str(tok), {"programs": str(p), "talk": str(a)})


def test_swap_puts_another_adapter_on_a_seat_and_back(trunk, tmp_path):
    from cubbyllm.emit.seat_swap import swap_role
    first = trunk.adapter_dirs["talk"]
    with pytest.warns(UserWarning):                       # no base hash recorded on the test adapters
        old = swap_role(trunk, "talk", str(tmp_path / "models" / "talk_b"))
    assert old == first and trunk.adapter_dirs["talk"].endswith("talk_b") and "talk=talk_b" in trunk.name
    with pytest.warns(UserWarning):
        swap_role(trunk, "talk", old)
    assert trunk.adapter_dirs["talk"] == first and "talk=talk_a" in trunk.name


def test_a_swap_that_fails_a_check_changes_nothing(trunk, tmp_path):
    from cubbyllm.emit.seat_swap import swap_role
    first = trunk.adapter_dirs["talk"]
    wide = _adapter(tmp_path / "models" / "talk_r16", "talk", rank=16)
    with pytest.raises(ValueError, match="layout"):
        swap_role(trunk, "talk", str(wide))
    other = _adapter(tmp_path / "models" / "talk_other_base", "talk", base_sha="f" * 64)
    with pytest.raises(ValueError, match="refused"):
        swap_role(trunk, "talk", str(other))
    with pytest.raises(KeyError):
        swap_role(trunk, "eye", first)
    assert trunk.adapter_dirs["talk"] == first and "talk=talk_a" in trunk.name


def test_the_trunks_are_found_once_through_the_seats(trunk):
    from cubbyllm.emit.seat_swap import describe, find_trunks
    brain = SimpleNamespace(emitter=SimpleNamespace(adapters={"programs": SimpleNamespace(inner=SimpleNamespace(trunk=trunk)),
                                                              "talk": SimpleNamespace(trunk=trunk)}), chat=None)
    found = find_trunks(brain)
    assert found == [trunk]
    d = describe(trunk)
    assert d["base"].endswith("base450m") and not d["loaded"]                 # short names: never a whole path
    assert {r: s.split("/")[-1] for r, s in d["seats"].items()} == {"programs": "programs_a", "talk": "talk_a"}
    assert not any(":" in s or s.startswith("/") for s in [d["base"], *d["seats"].values()])


def test_the_scan_names_exports_and_adapters_by_their_folder(trunk, tmp_path):
    from cubbyllm.emit.seat_swap import scan_models
    got = scan_models(str(tmp_path / "models"))
    assert [x["name"] for x in got["exports"]] == ["base450m"]
    assert {(a["name"], a["kind"]) for a in got["adapters"]} >= {("talk_a", "talk"), ("talk_b", "talk"), ("programs_a", "emitter")}
    assert all(not a["name"].startswith(("/", "\\")) and ":" not in a["name"] for a in got["adapters"])   # no paths


def test_generate_takes_the_lab_settings_for_its_turn_only(trunk, monkeypatch):
    calls = []
    fake = types.ModuleType("cubbyllm.ops.grilly_seats")
    fake.generate = lambda model, rows, n, eos, **kw: calls.append((n, kw["temperature"], kw["top_k"])) or [r + [1] for r in rows]
    import cubbyllm.ops
    monkeypatch.setitem(sys.modules, "cubbyllm.ops.grilly_seats", fake)
    monkeypatch.setattr(cubbyllm.ops, "grilly_seats", fake, raising=False)
    monkeypatch.setattr(trunk, "use", lambda role: None)
    monkeypatch.setattr(trunk, "_count", lambda *a: None)
    trunk.generate("talk", [[5]], 64, temperature=0.0, top_k=40)
    with overrides.scope({"*": {"temperature": 0.9}, "talk": {"top_k": 7, "max_new_tokens": 16}}):
        trunk.generate("talk", [[5]], 64, temperature=0.0, top_k=40)
        trunk.generate("programs", [[5]], 64, temperature=0.0, top_k=40)
        trunk.generate("talk", [[5]], 8, temperature=0.0, top_k=40)        # the Lab's cap never raises a seat's own
    assert calls == [(64, 0.0, 40), (16, 0.9, 7), (64, 0.9, 40), (8, 0.9, 7)]


# --- the routes, over a running server ---------------------------------------------------------------------------------

def call(url, headers=None, body=None):
    req = urllib.request.Request(url, headers=headers or {}, data=None if body is None else json.dumps(body).encode(),
                                 method="GET" if body is None else "POST")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.fixture()
def server(monkeypatch, tmp_path):
    from cubby_serve import api, lab
    monkeypatch.setenv("CUBBY_AUDIT_TOKEN", TOKEN)
    monkeypatch.delenv("CB_TALK_MODE", raising=False)
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>Cubby Lab</title>")
    (dist / "assets" / "a.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("no")
    monkeypatch.setattr(lab, "DIST", dist)
    loop = SimpleNamespace(history=[], _forms=None, calls={"asked": 0}, world=SimpleNamespace(), source=None, news=None)
    brain = SimpleNamespace(board=True, ask_loop=loop, worlds={}, cortices=set(), emitter=SimpleNamespace(name="fake"),
                            chat=SimpleNamespace(chem=SimpleNamespace(to_dict=lambda: {"dopamine": 0.5})), events=[],
                            harness=None, auth=None, board_chat=None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), api.make_handler(brain))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


OWNER = {"X-Audit-Token": TOKEN}


def test_off_the_lab_is_an_unknown_path_as_before(server, monkeypatch):
    monkeypatch.delenv("CB_LAB", raising=False)
    for path in ("/lab", "/lab/api/state"):
        assert call(server + path, OWNER) == call(server + "/no-such-page", OWNER)
    assert call(server + "/lab/api/turn", OWNER, {"text": "hi"})[0] == call(server + "/no-such-page", OWNER, {"text": "hi"})[0]


def test_on_the_page_to_anyone_the_api_to_the_owner_only(server, monkeypatch):
    monkeypatch.setenv("CB_LAB", "1")
    assert call(server + "/lab") == (200, b"<!doctype html><title>Cubby Lab</title>")
    assert call(server + "/lab/assets/a.js")[0] == 200
    assert call(server + "/lab/assets/../../secret.txt")[0] == 404
    assert call(server + "/lab/api/state")[0] == 403
    assert call(server + "/lab/api/turn", None, {"text": "hi"})[0] == 403
    code, body = call(server + "/lab/api/state", OWNER)
    got = json.loads(body)
    assert code == 200 and got["trunks"] == [] and got["flags"]["CB_LAB"] == "1" and got["built"]
    code, body = call(server + "/lab/api/body", OWNER)
    assert code == 200 and json.loads(body)["now"]["dopamine"] == 0.5
    assert call(server + "/lab/api/live?since=-1", OWNER)[0] == 200


def test_a_lab_turn_runs_under_its_settings_with_its_own_events(server, monkeypatch):
    from cubby_serve import post
    from cubbyllm.reasoning import events as ev
    monkeypatch.setenv("CB_LAB", "1")
    noise = threading.Event()

    def other_turn():                                    # a board turn on another thread, at the same time
        noise.wait(5)
        ev.emit("question", None, text="someone else's")

    def fake_rec(h, brain, text, req):
        q = ev.emit("question", None, text=text)
        noise.set()
        threading.Event().wait(0.2)
        ev.emit("answer", q, answer="4")
        return {"kind": "ask", "answer": "4", "verified": True, "seen": overrides.current("talk")}

    monkeypatch.setattr(post, "_board_rec", fake_rec)
    t = threading.Thread(target=other_turn)
    t.start()
    code, body = call(server + "/lab/api/turn", OWNER, {"text": "2+2?", "settings": {"talk": {"temperature": 0.9}}})
    t.join(5)
    got = json.loads(body)
    assert code == 200 and got["rec"]["seen"] == {"temperature": 0.9}
    assert [e["kind"] for e in got["events"]] == ["question", "answer"]
    assert got["events"][0]["text"] == "2+2?"
    assert overrides.current("talk") == {}
    code, body = call(server + "/lab/api/turn", OWNER, {"text": "2+2?", "settings": {"talk": {"temperature": 9}}})
    assert code == 400 and "temperature" in json.loads(body)["error"]
    code, body = call(server + "/lab/api/turn", OWNER, {"text": "2+2?", "settings": {"talk_mode": "loud"}})
    assert code == 400


def test_a_swap_names_its_adapter_under_the_models_folder_only(monkeypatch, tmp_path):
    from cubby_serve import lab
    monkeypatch.setenv("CUBBY_MODELS", str(tmp_path / "models"))
    assert lab._adapter("talk_b") == os.path.abspath(str(tmp_path / "models" / "talk_b"))
    for bad in ("../outside", "", "talk_b/../../x"):
        with pytest.raises(ValueError):
            lab._adapter(bad)


def test_behind_cubby_auth_the_lab_needs_lab_use():
    from cubby_serve.auth_gate import guarded, required
    assert guarded("/lab") and guarded("/lab/api/state") and guarded("/lab/assets/a.js")
    assert required("GET", "/lab/api/state") == ("lab:use",) and required("POST", "/lab/api/turn") == ("lab:use",)
    assert required("POST", "/board/plugins/x") == ("board:write",) and required("GET", "/board") == ("board:read",)
