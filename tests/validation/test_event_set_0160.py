"""Order 0160's fresh set: ruling 7's classes and rows, each form class asking the form as built, the kill class the
8 verb forms and ruling 11's two, and the bench's two arms."""
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation"),
                os.path.join(os.path.dirname(__file__), "..", "..", "validation", "builders")]
import bench_0160 as B  # noqa: E402
import event_set_0160 as E  # noqa: E402

from cubbyllm.reasoning import event_wordings as EW  # noqa: E402
from cubbyllm.reasoning.question_forms import FORMS  # noqa: E402


def test_ruling_7s_rows():
    n = {c: v[0] for c, v in E.CLASSES.items()}
    assert sum(n.values()) + 8 * 10 == 375
    assert sum(v for c, v in n.items() if c.startswith("kill_")) == 30 and sum(v for c, v in n.items() if c.startswith("f_")) == 105


def test_each_form_class_asks_a_built_form_and_the_kill_class_the_verb_forms():
    built = {f for _k, by in EW.FORMS_0160.values() for fs in by.values() for f in fs}
    asked = {t for c, (_n, _p, _l, a) in E.CLASSES.items() if c.startswith(("f_", "birthday", "dob", "pob")) for t in a.values()}
    assert asked == built
    verbs = {f for rel in ("place of birth", "date of birth", "place of death", "date of death")
             for t in ("present", "future") for f in FORMS[rel][1].get(t, [])}
    kill = {t for c, (_n, _p, _l, a) in E.CLASSES.items() if c.startswith("kill_") for t in a.values()}
    assert kill == verbs | {"Where's {S} born?", "{S}'s born where?"}
    assert set(E.KILL_BOTH) == {19, 569, 20, 570}


def test_the_two_arms(monkeypatch):
    for f in ("CB_EVENT_WORDINGS", "CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION"):
        monkeypatch.setenv(f, "0")
    assert B.arm_env("served") == {"CB_EVENT_WORDINGS": "1"} and os.environ.get("CB_PLACE_SUBJECT") is None
    assert B.arm_env("stage", flag_off=True) == {f: "1" for f in ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")}
    assert os.environ.get("CB_EVENT_WORDINGS") is None
    assert len(B.arm_env("stage")) == 4
