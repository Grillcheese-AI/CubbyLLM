"""Order 0120 (CB_THINK=1): the seat proposes the route from a closed menu, the harness decides whether each runs.

Pinned: the route read off the program (order, once, at most 3, off-menu rejected); off = one frame, no ``think`` on
the row; a refused route hands over to the next under ONE budget, its exchange taken back out of the history; a
proposal never widens a kind's grant; ``CB_THINK_ROUTES=1`` is one route; no proposer or no valid item = the
thalamus's route.
"""
from __future__ import annotations

import json
import pathlib
import sys
import types

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from test_harness import GRANTS, NEVER_LIVE, FakeBrain, make  # noqa: E402

from cubbyllm.reasoning import think_route as TR  # noqa: E402


class Seat:
    """An emitter whose route program is fixed: what the 450M's route role would write."""

    def __init__(self, items=None, raw=None):
        self.raw = raw if raw is not None else TR.program(items or [])
        self.calls = 0

    def emit(self, text, max_new_tokens=64):
        self.calls += 1
        return self.raw


class TalkingBrain(FakeBrain):
    """The fake brain with a chat history: every frame's exchange lands in it, as `chat.mediate` does."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.chat = types.SimpleNamespace(history=[])

    def turn(self, text, feedback=None, frame=None):
        if frame is not None and frame.kind == "learn" and "?" in text:    # a question is not a statement to keep
            rec = {"reply": "That is not something to keep.", "dont_know": True, "kind": "learn", "learn": {}}
        else:
            rec = super().turn(text, feedback, frame)
        self.chat.history.append({"user": text, "reply": rec.get("reply"), "frame": getattr(frame, "frame_id", None)})
        return rec


def booted(tmp_path, monkeypatch, items=None, raw=None, brain=None):
    h, led, reg, writes = make(tmp_path, monkeypatch)
    if brain is not None:
        h.brain = brain(reg, h.brain.store_path)
    h.boot()
    if items is not None or raw is not None:
        h.proposer = TR.Proposer(Seat(items, raw))
    return h, led


def row(led, rec):
    """The turn's ledger row (its JSON is the record's program field)."""
    return json.loads(led.get(rec["ledger"])["program"])


# ── the route, read off the program ─────────────────────────────────────────
def test_the_route_is_read_in_order_once_at_most_three_and_off_menu_items_are_rejected():
    raw = ('bind frame, ROUTE2, "talk"; bind frame, ROUTE1, "facts"; bind frame, ROUTE3, "talk"; '
           'bind frame, ROUTE4, "shell"; bind frame, ROUTE5, "memory"; bind frame, ROUTE6, "web";')
    items, rejected = TR.parse(raw, menu=("facts", "memory", "talk"))
    assert items == ["facts", "talk", "memory"] and rejected == ["shell", "web"]
    assert TR.parse(TR.program(["memory", "facts"]), menu=TR.MENU) == (["memory", "facts"], [])
    assert TR.parse("no route here") == ([], [])


def test_the_served_menu_is_facts_plans_memory_talk_and_math_only_with_its_helper(monkeypatch):
    monkeypatch.delenv("CB_MATH_HELPER", raising=False)
    assert TR.served() == ("facts", "plans", "memory", "talk")
    monkeypatch.setenv("CB_MATH_HELPER", "1")
    assert TR.served() == ("facts", "math", "plans", "memory", "talk")


# ── off ─────────────────────────────────────────────────────────────────────
def test_off_runs_the_thalamus_once_and_the_row_has_no_think(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_THINK", raising=False)
    h, led = booted(tmp_path, monkeypatch, items=["talk"])
    rec = h.turn("when was y?")
    assert rec["status"] == "refused" and h.proposer.emitter.calls == 0
    got = row(led, rec)
    assert "think" not in got and got["frame"].endswith("/0/0") and got["kind"] == "task"


# ── on ──────────────────────────────────────────────────────────────────────
ROUTES = {"facts": {"cortex": "reasoning"}, "talk": {"cortex": "talk"}, "memory": {"cortex": "memory"}}


def plain_routes(monkeypatch):
    """Each item as the fake brain's route (the fake has no worlds to look up): the loop's mechanics alone."""
    monkeypatch.setattr(TR, "item_route", lambda brain, item, text, base: (dict(ROUTES[item], proposed=item), "proposed"))


def test_a_refused_route_hands_over_to_the_next_under_one_budget(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    plain_routes(monkeypatch)
    h, led = booted(tmp_path, monkeypatch, items=["memory", "facts"], brain=TalkingBrain)
    h.brain.chat.history.clear()                                            # the boot's preflight turns
    rec = h.turn("when was x?")
    assert rec["status"] == "answered" and rec["reply"] == "It was 1683."
    think = row(led, rec)["think"]
    assert [(a["item"], a["status"]) for a in think["attempts"]] == [("memory", "refused"), ("facts", "answered")]
    assert think["rescued"] and think["routes_run"] == 2 and think["thalamus"] == "facts"
    frames = [a["frame"] for a in think["attempts"]]
    assert frames[0].endswith("/0/0") and frames[1].endswith("/r2")
    assert [x["reply"] for x in h.brain.chat.history] == ["It was 1683."]   # the refused exchange left the history
    assert row(led, rec)["budget"]["spent"].get("reads") == 1                # the facts route's read, on the turn's budget


def test_no_unchecked_answer_follows_a_refused_check(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    plain_routes(monkeypatch)
    h, led = booted(tmp_path, monkeypatch, items=["facts", "talk", "memory"], brain=TalkingBrain)
    rec = h.turn("when was y?")
    think = row(led, rec)["think"]
    assert rec["status"] == "refused" and rec["reply"] == "The facts don't say."
    assert [(a["item"], a["status"]) for a in think["attempts"]] == [("facts", "refused"), ("talk", "skipped"),
                                                                       ("memory", "skipped")]
    assert TR.may_follow("facts", ["memory"]) and not TR.may_follow("talk", ["math"]) and TR.may_follow("talk", [])


def test_a_proposal_never_widens_a_kinds_grant(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    seen = []
    h, led = booted(tmp_path, monkeypatch, items=["memory", "talk"])
    h.on_event = lambda e: seen.append(e) if e.get("kind") == "frame" else None
    rec = h.turn("remember that the sky is green")
    for e in seen:
        assert set(e["allowed"]) <= set(GRANTS[e["turn_kind"]]) - NEVER_LIVE


def test_off_menu_routes_run_nothing_and_the_thalamus_routes(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    h, led = booted(tmp_path, monkeypatch, raw='bind frame, ROUTE1, "shell"; bind frame, ROUTE2, "web";')
    rec = h.turn("hello")
    think = row(led, rec)["think"]
    assert think["rejected"] == ["shell", "web"] and think["fallback"] == "thalamus" and rec["reply"] == "Hi."


def test_one_route_when_the_read_asks_for_one(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    monkeypatch.setenv("CB_THINK_ROUTES", "1")
    h, led = booted(tmp_path, monkeypatch, items=["facts", "talk"])
    rec = h.turn("when was y?")
    think = row(led, rec)["think"]
    assert rec["status"] == "refused" and [a["item"] for a in think["attempts"]] == ["facts"] and not think["rescued"]


def test_an_item_that_cannot_start_is_refused_before_anything_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    h, led = booted(tmp_path, monkeypatch, items=["memory", "facts"])
    rec = h.turn("when was x?")
    think = row(led, rec)["think"]
    assert think["attempts"][0] == {"item": "memory", "status": "refused", "why": "no statement to keep"}
    assert think["attempts"][1]["frame"].endswith("/0/0") and rec["reply"] == "It was 1683."


def test_no_proposer_is_the_thalamus(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_THINK", "1")
    h, led = booted(tmp_path, monkeypatch)
    rec = h.turn("when was x?")
    think = row(led, rec)["think"]
    assert think["proposer"] == "none" and think["fallback"] == "thalamus" and rec["reply"] == "It was 1683."


def test_a_seat_that_fails_proposes_nothing():
    class Broken:
        def emit(self, text, max_new_tokens=64):
            raise RuntimeError("the card is busy")
    got = TR.Proposer(Broken()).propose("when was x?")
    assert got["items"] == [] and "the card is busy" in got["error"]


@pytest.mark.parametrize("base,item", [({"cortex": "reasoning"}, "facts"), ({"cortex": "talk"}, "talk"),
                                       ({"cortex": "memory"}, "memory"), ({"cortex": "help"}, "help")])
def test_the_thalamus_route_as_a_menu_item(base, item):
    assert TR.thalamus_item(base) == item


# ── the seat: wired only with the flag and an adapter; its read scores the first item ───────────────
def test_the_route_seat_is_added_only_with_the_flag_and_an_adapter(monkeypatch, tmp_path):
    dirs: dict = {}
    trunk = types.SimpleNamespace(adapter_dirs=dirs, max_ctx=2048, generate=lambda *a, **k: [[]],
                                  add_role=lambda role, path: dirs.__setitem__(role, path))
    monkeypatch.delenv("CB_THINK", raising=False)
    monkeypatch.setenv("CB_THINK_ADAPTER", str(tmp_path))
    assert TR.seat(trunk) is None and dirs == {}
    monkeypatch.setenv("CB_THINK", "1")
    monkeypatch.delenv("CB_THINK_ADAPTER")
    assert TR.seat(trunk) is None and dirs == {}
    monkeypatch.setenv("CB_THINK_ADAPTER", str(tmp_path))
    seat = TR.seat(trunk)
    assert dirs == {"route": str(tmp_path)} and seat.role == "route"


def test_the_seats_route_read_scores_the_first_item():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
    from route_read_torch_0120 import score
    got = score("facts", [TR.program(["facts"]), TR.program(["talk", "facts"]), "no route",
                          'bind frame, ROUTE1, "shell";'])
    assert got == {"n": 4, "right": 1, "right_share": 0.25, "first_items": {"facts": 1, "talk": 1}, "no_route": 2,
                   "off_menu": {"shell": 1}}


def test_the_rows_carry_the_emitters_prompt_and_a_val_split_of_the_train_rows():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
    from route_rows_0120 import LABELS, trainer_rows
    train = [{"item": "plans", "source": "gsm8k", "text": f"q{i}", "program": TR.program(LABELS["plans"])} for i in range(128)]
    rows = trainer_rows(train, seed=120)
    assert sum(r["split"] == "val" for r in rows) == 2 and rows[0]["prompt"] == "Question:\nq0\nProgram:\n"
    assert TR.parse(rows[0]["program"], menu=TR.MENU) == (["plans", "math"], [])


def test_an_adapter_folder_has_a_sha_of_its_files(tmp_path):
    """The harness's 450M boot hashes its adapters, which are folders (order 0120 found it opening one as a file)."""
    from cubby_serve.harness_rules import file_sha
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "emitter_lora.json").write_text("{}")
    (tmp_path / "a" / "emitter_lora.safetensors").write_bytes(b"\x00" * 8)
    first = file_sha(tmp_path / "a")
    assert len(first) == 64 and first == file_sha(tmp_path / "a")
    (tmp_path / "a" / "emitter_lora.json").write_text('{"rank": 16}')
    assert file_sha(tmp_path / "a") != first
    assert file_sha(tmp_path / "a" / "emitter_lora.json") != first          # a file is hashed as before
