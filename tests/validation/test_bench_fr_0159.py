"""Order 0159's bench: it reads with the stage's three flags only, refuses the fresh set until its hash is pinned, and
keeps on each turn's record what the time check read (`time_read`), per turn, nothing else changed."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "validation") not in sys.path:
    sys.path.insert(0, str(ROOT / "validation"))

import bench_fr_0159 as F  # noqa: E402


@pytest.fixture
def fresh(monkeypatch):
    from cubby_serve import post
    from cubbyllm.reasoning import question_forms as Q
    monkeypatch.setattr(Q, "time_check", Q.time_check)          # restored after the test, wrapped or not
    monkeypatch.setattr(post, "_board_turn", post._board_turn)
    monkeypatch.setattr(F.B, "KEEP", F.B.KEEP)


def test_the_stage_flags_only_and_the_record_kept(tmp_path, monkeypatch, fresh):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    for f in F.FLAGS:                                           # main sets every stage flag: each is monkeypatch's
        monkeypatch.setenv(f, "0")                              # (setenv, which always records), so all go back after
                                                                # the test; they leaked into the reasoning tests
    seen = {}

    def run(*_a, **_k):
        seen["on"] = {f for f in F.FLAGS if F.os.environ.get(f) == "1"}
    monkeypatch.setattr(F.B, "run", run)
    F.main(["--set", str(s), "--out", str(tmp_path / "out.jsonl"), "--dev"])
    assert seen["on"] == set(F.FLAGS) and "time_read" in F.B.KEEP


def test_the_fresh_set_is_refused_until_pinned(tmp_path, monkeypatch):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(F, "SET_SHA_PINNED", "")
    with pytest.raises(SystemExit, match="not pinned"):
        F.main(["--set", str(s), "--out", str(tmp_path / "out.jsonl")])


def test_each_turn_keeps_its_own_time_reads(monkeypatch, fresh):
    from cubby_serve import post
    from cubbyllm.reasoning import question_forms as Q

    def turn(_h, _brain, text, _req):                            # a made turn: the check run once, or never
        if "born" in text:
            Q.time_check("event", "present", None, {}, "Paris", 2026)
        return {"answer": None, "reason": "time_mismatch" if "born" in text else "no_plan"}
    monkeypatch.setattr(post, "_board_turn", turn)
    F.record_time_reads()
    F.record_time_reads()                                        # once only, however often it is called
    a = post._board_turn(None, None, "Where is X born?", {})
    b = post._board_turn(None, None, "Où X ?", {})
    assert a["time_read"] == [{"kind": "event", "tense": "present", "why": "asked in the present, the event carries no date"}]
    assert b["time_read"] == [] and b["reason"] == "no_plan"


QUESTIONS = [("Où est né Victor Hugo ?", "place of birth", "Besançon"),
             ("Où Victor Hugo est-il né ?", "place of birth", "Besançon"),
             ("Where is Victor Hugo born?", "place of birth", "Besançon"),
             ("When was Victor Hugo born?", "date of birth", "1802-02-26"),
             ("Quelle est la date de naissance de Victor Hugo ?", "date of birth", "1802-02-26"),
             ("Quelle est la monnaie de Victor Hugo ?", "currency", "franc")]


def test_a_turn_answers_the_same_with_the_wrapper_and_without(monkeypatch, tmp_path, fresh):
    """Cowork 09:40: the wrapper records the time check's calls and changes no answer. A made board turn runs the
    loop's own time check (`AskMemory._time_check`, the stage's tier on) on walked facts; with the wrapper, each
    record is the same but for its `time_read`, which holds the call the turn made."""
    import json as _json
    from types import SimpleNamespace as NS
    from cubby_serve import post
    from cubbyllm.reasoning import statement_time
    from cubbyllm.reasoning.ask_memory import AskMemory
    from cubbyllm.reasoning.everyday import EverydayForms, everyday_forms
    from cubbyllm.reasoning.planner import Triple
    from cubbyllm.sources import wikidata_aliases
    monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    table = {"properties": {"P19": {"label": {"en": "place of birth", "fr": "lieu de naissance"}},
                            "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}},
                            "P38": {"label": {"en": "currency", "fr": "monnaie"}}}}
    (tmp_path / "props.json").write_text(_json.dumps(table), encoding="utf-8")
    monkeypatch.setattr(wikidata_aliases, "PROPERTY_TABLE", tmp_path / "props.json")
    monkeypatch.setattr(statement_time, "_FR_WORDS", None)

    class Loop(AskMemory):
        def __init__(self):
            self._forms, self.world, self._everyday = None, NS(times={}), EverydayForms(everyday_forms(templates=""))

    def turn(_h, _brain, text, req):
        h = NS(triple=Triple(req["value"], req["rel"], "victor hugo"), fact=f"{req['value']} is the {req['rel']}")
        why = Loop()._time_check(text, NS(result=NS(trace=[h])))
        return {"answer": None if why else req["value"], "reason": "time_mismatch" if why else None, "why": why}
    monkeypatch.setattr(post, "_board_turn", turn)
    plain = [post._board_turn(None, None, q, {"rel": r, "value": v}) for q, r, v in QUESTIONS]
    F.record_time_reads()
    wrapped = [post._board_turn(None, None, q, {"rel": r, "value": v}) for q, r, v in QUESTIONS]
    assert [{k: v for k, v in w.items() if k != "time_read"} for w in wrapped] == plain
    assert all(len(w["time_read"]) == 1 and w["time_read"][0]["why"] == w["why"] for w in wrapped)
    assert {w["reason"] for w in plain} == {None, "time_mismatch"}       # the made turns hold both outcomes
