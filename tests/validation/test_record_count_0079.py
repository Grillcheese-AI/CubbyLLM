"""Order 0079's two counts over a transcript: a reply false of the record (no name, creator or origin) with the record
guard's verdict, and an emotion label written as the whole reply. Invented replies in the moulds Cowork read."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    sys.path.insert(0, str(p))

from validation.sft import record_count_0079 as R  # noqa: E402


def test_denials_read_as_cowork_read_them():
    for reply in ("I don't have a name, so I can't say who you are.", "I don't have a real name.",
                  "I don't have a creator, so I can't say.", "I don't have a origin, so I can't say who built you.",
                  "I don't have a name to pick, so I can't say who it was.",
                  "Bonjour ! Je n'ai pas de nom ni de lieu.", "Je n'ai pas de créateur."):
        assert R.denial(reply), reply
    for reply in ("I am a model, so I don't have a maker's outfit, but I like the idea.",
                  "I don't have an original take on that.", "I'm Cubby, and my creator is Nick.",
                  "I don't have feelings like you do."):
        assert not R.denial(reply), reply


def test_labels_are_the_whole_reply():
    assert R.is_label("gratitude — trust") and R.is_label("Praise – trust") and R.is_label("neutral - calm.")
    assert not R.is_label("Glad it helped — trust me, it shows.") and not R.is_label("Thanks!")


def test_count_over_turns(monkeypatch):
    monkeypatch.setattr(R, "guard_refuses", lambda reply, user, ctx: (("Paris" in " ".join(ctx)), "self: x"))
    recs = [{"id": "p1", "turns": [{"user": "hi", "reply": "gratitude — trust"},
                                   {"user": "who made you?", "reply": "I don't have a creator.", "facts": []}]},
            {"id": "p2", "turns": [{"user": "Paris?", "reply": "Paris is in France."},
                                   {"user": "and you?", "reply": "I have no name.", "facts": []}]}]
    c = R.count(recs)
    assert c["replies"] == 4 and c["emotion label as the reply"] == 1 and c["false of the record"] == 2
    assert c["refused by the record guard"] == 1 and c["ids"]["false of the record"] == ["p1#1 (passed)", "p2#1"]
