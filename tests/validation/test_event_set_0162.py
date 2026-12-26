"""Order 0162's set and its first-ask block: the classes Cowork set (21:46, 22:37), the row order as the read order,
the counts set's order, and the bench's undo around a first-ask block with each row's held labels."""
import os
import sys
import types

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation"),
                os.path.join(os.path.dirname(__file__), "..", "..", "validation", "builders")]
import bench_0162 as B  # noqa: E402
import event_set_0162 as S  # noqa: E402
import pytest  # noqa: E402
from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE  # noqa: E402
needs_property_table = pytest.mark.skipif(not PROPERTY_TABLE.exists(), reason="needs the built Wikidata property table")


def test_the_classes():
    assert {c: v[0] for c, v in S.FIRST.items()} == {f"first_{c}": 10 for c in S.NOUNS}
    assert {c: v[0] for c, v in S.LATER.items()} == {f"later_{c}": 20 for c in S.NOUNS}
    assert {v[1] for v in S.FIRST.values()} == {569, 19, 570, 20}
    n = {c: v[0] for c, v in S.OLD.items()}
    assert n["birthplace_of"] == n["birthplace_poss"] == 20 and n["ctl_en"] == n["ctl_fr"] == 20   # ruling 3, 23:13
    assert sum(v for c, v in n.items() if c.startswith("f_")) == 105 and len([c for c in n if c.startswith("f_")]) == 7
    assert sum(S.KILL[c][0] for c in S.KILL) == 30 and len(S.KILL) == 10
    assert not {"birthday_what", "birthday_when", "dob_poss", "pob_poss"} & set(S.OLD)
    assert sum(n.values()) + 60 + 120 + 8 * 10 == 475


def stub(monkeypatch):
    def draw(st, pool, cls, n, pid, lang, asks, salt, spent, used, extra=None):
        return [{"id": f"{cls}_000", "cls": cls, "pid": f"P{pid}", "spent": len(spent)}]
    monkeypatch.setattr(S.F, "draw", draw)
    monkeypatch.setattr(S.E, "draw_kill", draw)
    monkeypatch.setattr(S.F, "unseen", lambda *a: [{"id": "unseen_00_000", "cls": "unseen"}])


def test_the_row_order_is_the_read_order(monkeypatch):
    stub(monkeypatch)
    rows = S.build(None, {"en": [], "fr": []}, "salt", {("Q1", "P19")}, [])
    cls = [r["cls"] for r in rows]
    assert cls == [*S.FIRST, *S.OLD, *S.LATER, "unseen"]
    assert [r.get("block") for r in rows] == ["first"] * 6 + [None] * len(S.OLD) + ["later"] * 6 + [None]
    assert cls.index("ctl_fr") < cls.index("later_birthday_what")          # later ask after the controls


def test_the_counts_set_first_ask_the_kill_class_then_later_ask_nothing_spent(monkeypatch):
    stub(monkeypatch)
    rows = S.build_dev(None, [("Q1", "Ada")], "salt")
    assert [r["cls"] for r in rows] == [*S.FIRST, *S.KILL, *S.LATER]
    assert all(r["spent"] == 0 for r in rows)


class FakeMark:
    made = []

    def __init__(self, brain):
        self.seconds, self.undos = 0.5, 0
        FakeMark.made.append(self)

    def undo(self):
        self.undos += 1
        return {"seconds": 0.1}


@needs_property_table
def test_the_undo_before_every_first_ask_row_and_after_the_block(monkeypatch):
    import reset_0162
    monkeypatch.setattr(reset_0162, "Mark", FakeMark)
    FakeMark.made.clear()
    brain = types.SimpleNamespace(ask_loop=types.SimpleNamespace(known=types.SimpleNamespace(_rels=set())))
    hook, got = B.FirstAsk(), []
    blocks = ["first", "first", None, None, "later", "first", None]
    for k, b in enumerate(blocks):
        if k == 4:
            brain.ask_loop.known._rels |= {"place of birth", "birthplace", "date of birth"}
        got.append(hook({"id": str(k), "pid": "P19", **({"block": b} if b else {})}, brain))
    assert len(FakeMark.made) == 1 and got[0] == {"mark_s": 0.5, "held": []}
    assert ["undo_s" in g for g in got] == [False, True, True, False, False, True, True]
    assert FakeMark.made[0].undos == 4
    assert got[4]["held"] == ["birthplace", "place of birth"]               # the table's P19 names, not P569's


@needs_property_table
def test_the_hook_reads_its_own_table_and_leaves_the_brain_s_unloaded(monkeypatch):
    import reset_0162
    from cubbyllm.reasoning import place_relation as PR
    monkeypatch.setattr(reset_0162, "Mark", FakeMark)
    monkeypatch.setattr(PR, "_TABLE", None)
    brain = types.SimpleNamespace(ask_loop=types.SimpleNamespace(known=types.SimpleNamespace(_rels={"date of death"})))
    assert B.FirstAsk()({"id": "0", "pid": "P570", "block": "first"}, brain)["held"] == ["date of death"]
    assert PR._TABLE is None


def test_the_read_loop_never_rebinds_its_hook():
    """The loop's retry already names a local `before` (the network count): the hook's name is never assigned in it."""
    import ast
    import inspect
    import bench_loop_wrongs_0150 as L
    fn = ast.parse(inspect.getsource(L.run)).body[0]
    assert "before_row" in [a.arg for a in fn.args.args]
    assigned = {t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert "before_row" not in assigned
    assert "before_row=" in inspect.getsource(B.main)
