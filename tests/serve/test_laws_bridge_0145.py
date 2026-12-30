"""Order 0145: the host reaches MoWM's law checks as a subprocess (a stand-in script here, MoWM's own in use); an
error or a dead checker gives cant_check, never a pass; with the flag off nothing is mounted."""
from __future__ import annotations

import sys
import textwrap

from cubby_serve import laws_bridge as LB

STUB = textwrap.dedent('''
    import json, sys
    for raw in sys.stdin:
        req = json.loads(raw)
        if "boom" in req["text"]:
            print(json.dumps({"error": "ValueError: boom"}), flush=True)
        else:
            print(json.dumps({"verdict": "breaks", "body": req["body"], "need": [], "laws": [
                {"law": "speed", "status": "breaks", "axiom": None, "numbers": {"v_over_c": 2.0}, "need": None,
                 "fix": "a speed below the speed of light (v < c)", "sources": []}]}), flush=True)
''')


def _bridge(tmp_path):
    pkg = tmp_path / "mowm" / "laws"
    pkg.mkdir(parents=True)
    (tmp_path / "mowm" / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "__main__.py").write_text(STUB)
    return LB.MowmLaws(str(tmp_path), sys.executable)


def test_one_line_in_one_verdict_out_kept_open(tmp_path):
    b = _bridge(tmp_path)
    r = b("Build a ship at twice the speed of light", None, "Earth")
    assert r["verdict"] == "breaks" and r["laws"][0].law == "speed" and r["laws"][0].numbers["v_over_c"] == 2.0
    pid = b.proc.pid
    assert b("again", None, "Moon")["body"] == "Moon" and b.proc.pid == pid
    b.close()


def test_an_error_is_cant_check_never_a_pass(tmp_path):
    b = _bridge(tmp_path)
    r = b("boom", None, "Earth")
    assert r["verdict"] == "cant_check" and "boom" in r["need"][0]
    b.close()
    dead = LB.MowmLaws(str(tmp_path), str(tmp_path / "no-python"))
    assert dead("x", None, "Earth")["verdict"] == "cant_check"


def test_off_nothing_is_mounted(monkeypatch):
    monkeypatch.delenv("CB_REQUEST_KIND", raising=False)
    brain = type("B", (), {})()
    assert LB.mount(brain) is False and not hasattr(brain, "laws")


def test_the_facts_file_is_handed_in_with_its_sources(tmp_path, monkeypatch):
    import json
    f = tmp_path / "facts.json"
    f.write_text(json.dumps({"density:air": [1.225, "a source, p. 3"]}))
    monkeypatch.setenv("CUBBY_LAW_FACTS", str(f))
    assert LB.load_facts() == {"density:air": (1.225, "a source, p. 3")}
    monkeypatch.setenv("CUBBY_LAW_FACTS", str(tmp_path / "none.json"))
    assert LB.load_facts() == {}
