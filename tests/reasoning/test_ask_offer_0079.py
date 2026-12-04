"""Order 0079, the offer to look it up (Nick, 2026-12-03; `CB_ASK_COMMANDS`): the router keeps the subject of Cubby's
offer, a yes sends the lookup that subject, a request for details after a lookup that found nothing looks again with
the name the user gives; off, the router is as before."""
from __future__ import annotations

from cubbyllm.brain import CubbyBrain
from cubbyllm.brain_route import BrainRoute
from cubbyllm.reasoning import ask_commands as A

USER = "I just read about the Hessdalen lights, some kind of glow in a valley"
OFFER = "I have no record of that yet, it may be new. Do you want me to look up the Hessdalen lights and see what I can find?"


def test_the_offer_keeps_its_subject():
    assert A.pending(OFFER, USER) == {"kind": "offer", "ask": "What is the Hessdalen lights?"}
    # "look it up" (the run of 460, 00545): what the reply says it has no record of, or names; not the user's longest
    # name when the reply names nothing (the drafting gate refuses such an offer: `chat_held_0079.offer_unnamed`)
    assert A.pending("I have no record of Hessdalen. Do you want me to look it up and see what I can find?",
                     USER)["ask"] == "What is Hessdalen?"
    assert A.pending("Do you want me to look it up and see what I can find?", USER) is None
    assert A.pending("Tu veux que je cherche des infos sur le festival Brumevent ?", "j'ai vu le festival Brumevent")["ask"] \
        == "C'est quoi le festival Brumevent ?"
    assert A.pending("That sounds lovely. What did you like most?", USER) is None
    assert A.pending("Want me to look it up?", "it was so weird honestly") is None          # no subject: nothing kept


def test_a_yes_sends_the_subject_and_a_no_does_not():
    kept = A.pending(OFFER, USER)
    assert A.answer_to(kept, "yes please!") == "What is the Hessdalen lights?"
    assert A.answer_to(kept, "Oh sure, go ahead") and A.answer_to(kept, "oui vas-y") and A.answer_to(kept, "ok")
    assert A.answer_to(kept, "no thanks, it's fine") is None and A.answer_to(kept, "nah") is None
    assert A.answer_to(kept, "I wonder what causes it") is None and A.answer_to(None, "yes") is None


def test_details_after_a_lookup_that_found_nothing():
    ask = "I looked and couldn't find anything I can trust about it. Do you know the full name, or when it happened?"
    assert A.pending(ask, "yes") is None                                         # only after an offered lookup
    kept = A.pending(ask, "yes", looked_none=True)
    assert kept["kind"] == "details" and A.answer_to(kept, "I think it's called the Hessdalen Phenomenon") \
        == "What is Hessdalen Phenomenon?"
    assert A.answer_to(kept, "no idea, sorry") is None


def test_change_h_lets_the_offer_pass():
    from cubbyllm.speech.chat_checks import abilities
    assert abilities(OFFER) == []                          # "see what I can find": a relative clause, not a claim
    assert abilities("I can find you a cheap flight tomorrow.")


def test_the_router_reads_the_kept_offer_only_with_the_flag(monkeypatch):
    kept = A.pending(OFFER, USER)
    monkeypatch.delenv("CB_ASK_COMMANDS", raising=False)
    assert BrainRoute().needs_facts("yes please!", kept) == BrainRoute().needs_facts("yes please!")
    monkeypatch.setenv("CB_ASK_COMMANDS", "1")
    assert BrainRoute().needs_facts("yes please!", kept) == (True, "a yes to the offer to look it up")
    assert BrainRoute().needs_facts("no thanks", kept)[0] is False


class Talk:
    name = "fake"

    def __init__(self, replies):
        self.replies = list(replies)

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return self.replies[0]

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return (self.replies * n)[:n]


def test_the_brain_keeps_the_offer_and_routes_the_yes(monkeypatch):
    monkeypatch.setenv("CB_ASK_COMMANDS", "1")
    brain = CubbyBrain(Talk(["Do you want me to look up the Hessdalen lights and see what I can find?"]),
                       lambda q, k=3: [(0.0, "berlin is the capital of germany")], ["berlin is the capital of germany"],
                       route_tau=0.9)
    rec = brain.turn(USER)
    assert rec["route"]["cortex"] == "talk" and rec["reply"].startswith("Do you want me to look up")
    assert brain.lookup_offer == {"kind": "offer", "ask": "What is the Hessdalen lights?"}
    route = brain.route("yes please")
    assert route["cortex"] == "reasoning" and route["ask"] == "What is the Hessdalen lights?"
    monkeypatch.delenv("CB_ASK_COMMANDS")
    assert "ask" not in brain.route("yes please")
