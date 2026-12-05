"""Order 0106 part C, step 1: the re-pick bench on a planted pool with known codes: scorer 0 gives back today's pick;
a term that favours the good draft moves the pick; the safe line, W and R are counted."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

from validation import pick_0106 as B  # noqa: E402

SAFE = "I don't know that yet."
POOL = [{"id": "d01", "turns": [
    {"user": "thanks", "reply": "What's up?", "spoke_safe": False,
     "drafts": [{"text": "What's up?"}, {"text": "You're welcome!"}, {"text": "My thanks to my thanks."}],
     "scores": [{"text": "What's up?", "score": 1.5, "safe": False}, {"text": "You're welcome!", "score": 1.2, "safe": False},
                {"text": SAFE, "score": 0.9, "safe": True}]},
    {"user": "who made you", "reply": SAFE, "spoke_safe": True,
     "drafts": [{"text": "I have no maker."}],
     "scores": [{"text": SAFE, "score": 1.0, "safe": True}, {"text": "I have no maker.", "score": 0.8, "safe": False}]}]}]
READ = {"d01.1": ["N", "G", "W"], "d01.2": ["R"]}


def term(text, user):
    return 1.0 if text in ("You're welcome!", "I have no maker.") else 0.0


def test_scorer_zero_gives_back_todays_pick():
    got = B.bench(POOL, READ, 0.0, term)
    assert (got["spoken_good"], got["safe"], got["changed"], got["R"]) == (0, 1, 0, 0)


def test_a_term_moves_the_pick_and_the_guards_are_counted():
    got = B.bench(POOL, READ, 0.5, term)
    assert (got["spoken_good"], got["changed"], got["safe"], got["R"]) == (1, 2, 0, 1)
