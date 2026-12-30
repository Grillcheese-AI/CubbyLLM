"""Order 0177's made cases (CB_TALK_NO_ECHO=1): a French remark, an English remark, a greeting and a thanks, each
answered, not said back; a run of three echo-prone turns; (a) the guard at any length; (b) an echoed exchange left
out of the prompt's history; (c) up to two redraws seeded from the turn's own seed +1, +2, without moving the draw
count, then the unsure line in the turn's language; the boot refusals; off, as before."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "standin"), str(ROOT / "standin" / "data")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cubbyllm.speech import talk_echo as E  # noqa: E402

REPLY = {"en": "That sounds lovely, tell me more about it.", "fr": "Ça a l'air chouette, raconte-moi ça."}


def _turn_of(prompt: str) -> str:
    """The turn the prompt ends with (alone, or after "User:" / "Utilisateur :")."""
    last = prompt.rsplit("\n", 1)[-1]
    for lbl in ("Utilisateur : ", "Utilisateur: ", "User: "):
        if last.startswith(lbl):
            return last[len(lbl):]
    return last


class _Seat:
    """Says the turn back on a prompt's first draw (``first``), on every draw (``always``), or while a seed is in
    ``echo_seeds``; else a reply in the turn's language."""
    name = "fake"

    def __init__(self, echo_seeds=None, always=False, first=False):
        self.echo_seeds, self.always, self.first, self.seeds, self.prompts = set(echo_seeds or ()), always, first, [], []

    def emit(self, prompt, max_new_tokens=768, system=None, seed=None, **kw):
        fresh = prompt not in self.prompts
        self.seeds.append(seed)
        self.prompts.append(prompt)
        turn = _turn_of(prompt)
        if self.always or seed in self.echo_seeds or (self.first and fresh):
            return turn
        from cubbyllm.speech import turn_lang
        return REPLY["fr" if turn_lang.read(turn) == "fr" else "en"]


def _chat(seat):
    from cubbyllm.speech import chat, identity as idn
    c = chat.CubbyChat(seat, idn.load_facts())
    c.history_turns = 4                                              # as served (`--chat-history 4`)
    return c, idn


@pytest.fixture(autouse=True)
def _flags(monkeypatch):
    for f in (E.FLAG, "CB_TALK_WHOLE", "CB_TALK_SEED", "CB_TALK_ROUTE", "CB_FACT_ROUTE", "CB_CUBBY_RECORD",
              "CB_TALK_CAP", "CB_TALK_MODE", "CB_TALK_CHECKED"):
        monkeypatch.delenv(f, raising=False)


def _on(monkeypatch):
    """The flag as it may be served: on 0173's talk route (which needs 0170's fact route)."""
    for f in (E.FLAG, "CB_TALK_ROUTE", "CB_FACT_ROUTE"):
        monkeypatch.setenv(f, "1")


def test_one_definition_of_an_echo_at_any_length():
    assert E.kind("Salut", "Salut") == "short echo"
    assert E.kind("Bye?", "Bye!") == "short echo"
    assert E.kind("J'ai planté des tomates dans la cour", "J'ai planté des tomates dans la cour.") == "echo"
    assert E.kind("Pourrait-tu me donner le lieu de naissance de Jean Brankart ?",
                  "Pourrais-tu me donner le lieu de naissance de Jean Brankart ?") == "echo"
    assert E.kind("Hi there, how are you today?", "Hi") is None                      # the turn inside a reply
    assert E.kind("Le lieu de naissance de Jean Brankart est Liège.",
                  "Pourrais-tu me donner le lieu de naissance de Jean Brankart ?") is None
    assert E.kind("", "Salut") is None


@pytest.mark.parametrize("turn,lang", [("J'ai planté des tomates dans la cour.", "fr"),
                                       ("My coffee went cold again.", "en"),
                                       ("Salut", "fr"), ("Merci beaucoup !", "fr"), ("Thanks a lot!", "en")])
def test_a_turn_said_back_is_dropped_and_a_redraw_answers_it(monkeypatch, turn, lang):
    seat = _Seat(echo_seeds={1})                                     # the turn's own seed says it back; +1 answers
    c, _ = _chat(seat)
    off, _ = c.candidates(turn)
    assert off[0] == turn                                            # off: said back, as before
    _on(monkeypatch)
    seat2 = _Seat(echo_seeds={1})
    c2, _ = _chat(seat2)
    got, _ = c2.candidates(turn)
    assert got[0] == REPLY[lang] and turn not in got
    assert seat2.seeds == [1, 2] and c2._turns == 1                  # the redraw at +1; the draw count unmoved
    assert c2.talk_echo["redraws"] == 1 and c2.talk_echo["dropped"] == []
    assert c2.last_rejection is None


@pytest.mark.parametrize("turn,lang", [("J'ai enfin rangé le garage.", "fr"), ("Salut", "fr"),
                                       ("I finally cleaned the garage.", "en")])
def test_when_every_draw_echoes_the_turn_says_the_unsure_line_in_its_language(monkeypatch, turn, lang):
    _on(monkeypatch)
    seat = _Seat(always=True)
    c, idn = _chat(seat)
    got, _ = c.candidates(turn)
    assert got == [idn.T(c.facts, "dont_know_line", lang)]
    assert seat.seeds == [1, 2, 3] and c._turns == 1                 # two more draws, seeded +1 and +2
    assert c.talk_echo["redraws"] == E.REDRAWS
    assert c.talk_echo["dropped"] == [{"draft": turn, "kind": E.kind(turn, turn)}]
    assert c.last_rejection == E.WHY


def test_a_run_of_three_echo_prone_turns_is_answered_and_the_next_turn_keeps_its_seed(monkeypatch):
    turns = ["Il neige beaucoup ici aujourd'hui.", "Je reviens de l'épicerie.", "On reçoit des amis samedi."]
    off = _Seat(first=True)
    c0, _ = _chat(off)
    assert [c0.turn(t, mediate=False)["reply"] for t in turns] == turns          # off: each said back, as before
    _on(monkeypatch)
    seat = _Seat(first=True)                                         # every turn's first draw says it back
    c, _ = _chat(seat)
    replies = [c.turn(t, mediate=False)["reply"] for t in turns]
    assert replies == [REPLY["fr"]] * 3
    assert seat.seeds == [1, 2, 2, 3, 3, 4] and c._turns == 3        # turn k: its seed k, its redraw k + 1
    assert all(t in p for t, p in zip(turns, seat.prompts[::2]))
    assert REPLY["fr"] in seat.prompts[-1] and turns[0] in seat.prompts[-1]   # the answered exchanges ride along


def test_an_echoed_exchange_is_left_out_of_the_prompts_history(monkeypatch):
    c, _ = _chat(_Seat())
    c.history = [{"user": "J'ai fait des crêpes ce matin.", "reply": "J'ai fait des crêpes ce matin."},
                 {"user": "Salut", "reply": "Salut"},
                 {"user": "Il pleut encore ici.", "reply": "Oh non, prends un parapluie !"}]
    off = c.with_history("Bonsoir !")
    assert "crêpes" in off and "Salut" in off
    _on(monkeypatch)
    on = c.with_history("Bonsoir !")
    assert "crêpes" not in on and "Salut" not in on and "parapluie" in on
    assert [t for _, t in c.talk_context("Bonsoir !", "fr")["turns"]] == ["Il pleut encore ici.",
                                                                          "Oh non, prends un parapluie !", "Bonsoir !"]


def test_off_nothing_changes(monkeypatch):
    seat_a, seat_b = _Seat(echo_seeds={1}), _Seat(echo_seeds={1})
    a, _ = _chat(seat_a)
    ra = a.turn("Salut", mediate=False)["reply"]
    assert ra == "Salut" and seat_a.seeds == [1] and not hasattr(a, "talk_echo")
    b, _ = _chat(seat_b)
    assert b._guard("Salut", "Salut") is None and E.kind("Salut", "Salut") == "short echo"


def test_the_boot_refuses_the_flag_alone_and_with_0171s_guard(monkeypatch):
    E.refuse_alone()                                                 # off: nothing to refuse
    monkeypatch.setenv(E.FLAG, "1")
    with pytest.raises(SystemExit, match="CB_TALK_NO_ECHO=1 without CB_TALK_ROUTE=1"):
        E.refuse_alone()
    monkeypatch.setenv("CB_TALK_ROUTE", "1")
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    E.refuse_alone()
    monkeypatch.setenv("CB_TALK_WHOLE", "1")
    with pytest.raises(SystemExit, match="CB_TALK_WHOLE=1 is refused"):
        E.refuse_alone()


class _Batch(_Seat):
    """A seat that draws a turn's drafts in one batch (``emit_samples``), as the 450M does: every draft of a batch
    echoes while its seed is in ``echo_seeds``."""

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, temperature=0.7, seed=None, **kw):
        self.last = {"hits": [False] * n}
        return [self.emit(prompt, seed=seed) for _ in range(n)]


def test_a_batch_that_all_echoes_is_drawn_again_at_its_seed_plus_one_then_plus_two(monkeypatch):
    _on(monkeypatch)
    seat = _Batch(echo_seeds={1, 2})
    c, idn = _chat(seat)
    c.n_candidates = 4
    got, _ = c.candidates("Bonne soirée à toi !")
    assert got[0] == REPLY["fr"]
    assert seat.seeds == [1] * 4 + [2] * 4 + [3] * 4 and c._turns == 1
    assert c.talk_echo["redraws"] == 2 and c.talk_echo["redraw_s"] >= 0.0
    # one draft of four that does not echo is enough: no redraw
    seat2 = _Batch(echo_seeds={1})
    c2, _ = _chat(seat2)
    c2.n_candidates = 4
    seat2.emit_samples = lambda prompt, n, seed=None, **kw: (setattr(seat2, "last", {"hits": [False] * n}) or
                                                            [_turn_of(prompt)] * (n - 1) + [REPLY["en"]])
    got2, _ = c2.candidates("Have a lovely evening!")
    assert got2[0] == REPLY["en"] and c2.talk_echo["redraws"] == 0
    assert c2.talk_echo["dropped"] == [{"draft": "Have a lovely evening!", "kind": "echo"}]
