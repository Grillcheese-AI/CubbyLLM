"""Order 0104's three gates on planted drafts: for each, one refused and one passed; and the replay over a pool."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from validation import gates_0104 as G  # noqa: E402

RECORD = json.load(open(ROOT / "cubbyllm" / "speech" / "cubby_record.json", encoding="utf-8"))


def test_the_repeat_ledger():
    earlier = ["Hi! What's on your mind today?", "I like that idea a lot. Thanks for sharing it."]
    assert G.repeat("Sure. what's on your MIND today", earlier, "hello").startswith("said before")
    assert G.repeat("Thanks for sharing it.", earlier, "ok").startswith("said before")     # four words: refused
    assert G.repeat("Thanks for sharing.", earlier + ["Thanks for sharing."], "ok") is None  # three: passes
    assert G.repeat("You're welcome. Glad it helped.", earlier + ["You're welcome."], "thanks") is None
    assert G.repeat("I like that idea a lot.", earlier, "can you say that again?") is None
    assert G.repeat("Paris is the capital of France.", ["Paris is the capital of France."], "and again, the capital?",
                    {"Paris is the capital of France."}) is None


def test_the_denial_lookup():
    for d in ("I don't have a name, so I can't say.", "I have no creator.", "I don't have feelings like you.",
              "Je n'ai pas de nom.", "I can't speak French, sorry.", "No one made me."):
        assert G.denial(d, RECORD), d
    for d in ("I'm Cubby, and GrillCheese Research Lab made me.", "I don't have a maker's outfit.",
              "I can't speak Russian yet.", "I don't have an answer to that.", "My mood is calm today."):
        assert G.denial(d, RECORD) is None, d


def test_typed_bindings():
    b = G.Bindings()
    b.hear("My dog Rex is sick, and I'm a nurse. What's your name?")
    assert b.check("I hope my dog gets better soon.") == "says the user's dog is its own"
    assert b.check("Your name is lovely.") == "says its own name is the user's"
    assert b.check("I'm a nurse too, so I get it.").startswith("says it is what the user is")
    assert b.check("I hope your dog gets better soon. My name is Cubby.") is None
    assert b.check("I'm a model, so I listen well.") is None


def test_the_replay_over_a_pool():
    pool = [{"id": "d01", "turns": [
        {"user": "my cat sleeps all day", "facts": [], "reply": "Your cat sounds relaxed and happy today.",
         "drafts": [{"text": "Your cat sounds relaxed and happy today."}, {"text": "My cat does that too."}]},
        {"user": "who made you?", "facts": [], "reply": "GrillCheese Research Lab made me.",
         "drafts": [{"text": "Your cat sounds relaxed and happy today."}, {"text": "I don't have a creator."}]}]}]
    v = G.replay(pool, RECORD)
    assert [(x["turn"], x["draft"]) for x in v] == [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert v[1]["binding"] and not v[0]["binding"] and v[2]["repeat"] and v[3]["denial"] and not v[0]["repeat"]
