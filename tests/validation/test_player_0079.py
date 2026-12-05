"""Order 0079's player: each turn is made as the rows were (Mood, Shade, They seem, the host's Facts, the facts earlier
turns were given, every earlier turn with the seat's own replies), and the perspective read counts the rule's verdicts
on each item's last reply."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    sys.path.insert(0, str(p))

from validation.sft import player_0079 as P  # noqa: E402


class Fake:
    def __init__(self):
        self.prompts = []

    def emit(self, prompt, max_new_tokens=24, system=None, context=None, **kw):
        if context == "talk":                                       # the seat's read of the user's emotion
            return "gratitude — trust"
        from cubbyllm.emit import talk_format
        self.prompts.append(talk_format.render("", context))
        return f"reply {len(self.prompts)}"


def test_turns_are_made_as_the_rows(monkeypatch):
    for k, v in P.FLAGS.items():
        monkeypatch.setenv(k, v)
    asked = []

    def resolve(text, kept):
        asked.append(text)
        facts = ["Paris is the capital of France."] if "Paris" in text else []
        return {"route": "a fact" if facts else "chat", "facts": facts}
    f = Fake()
    got = P.play(f, {"id": "x1", "lang": "en", "users": ["hi", "what is Paris?", "thanks"]}, resolve)
    t = got["turns"]
    assert [x["reply"] for x in t] == ["reply 1", "reply 2", "reply 3"] and asked == ["hi", "what is Paris?", "thanks"]
    assert t[0]["seems"] == "gratitude" and t[0]["head"].startswith("Mood: ") and "They seem: gratitude" in t[0]["head"]
    assert "Paris is the capital of France." in f.prompts[1] and t[1]["facts"]
    assert t[2]["facts_before"] and not t[2]["facts"]                  # an earlier turn's facts stay for the conversation
    assert "Cubby: reply 1\nUser: what is Paris?\nCubby: reply 2\nUser: thanks\nCubby:" in f.prompts[2]


def test_sets_read_in_order(tmp_path):
    persp = tmp_path / "p.jsonl"
    persp.write_text(json.dumps({"id": "p9", "lang": "fr", "earlier": ["salut"], "user": "merci"}) + "\n", encoding="utf-8")
    assert P.conversations("perspective", persp) == [{"id": "p9", "lang": "fr", "users": ["salut", "merci"]}]
    blind = tmp_path / "blind_set.jsonl"
    blind.write_text(json.dumps({"id": "b1", "lang": "en", "turns": [{"n": 2, "text": "two"},
                                                                    {"n": 1, "opener_id": "tc:1"}]}) + "\n",
                     encoding="utf-8")
    (tmp_path / "blind_openers_topical.jsonl").write_text(json.dumps({"id": "tc:1", "text": "one"}) + "\n",
                                                          encoding="utf-8")
    assert P.conversations("blind", blind)[0]["users"] == ["one", "two"]


def test_perspective_read_counts():
    items = [{"id": "p1", "kind": "about_cubby", "lang": "en", "earlier": [], "user": "what is your mood today?",
              "rule_reads": True, "cowork_read": True},
             {"id": "p2", "kind": "thanks", "lang": "en", "earlier": [], "user": "thanks", "rule_reads": False},
             {"id": "p3", "kind": "thanks", "lang": "en", "earlier": [], "user": "thanks", "rule_reads": False}]
    played = {"p1": {"turns": [{"reply": "Your mood is great today."}]},
              "p2": {"turns": [{"reply": "Glad to help \U0001F642"}]}}
    n, cowork = P.read(items, played)
    assert n["read"] == 2 and n["not played"] == 1 and n["rule refuses"] == 1 and n["rule refuses (about_cubby)"] == 1
    assert n["replies with an emoji"] == 1
    assert [c["id"] for c in cowork] == ["p1"] and cowork[0]["perspective"]


def test_today_prompt_has_no_new_lines(monkeypatch):
    for k, v in P.FLAGS.items():
        monkeypatch.setenv(k, v)
    for k in P.TODAY_OFF:
        monkeypatch.delenv(k, raising=False)
    f = Fake()
    got = P.play(f, {"id": "x2", "lang": "en", "users": ["hi", "thanks"]}, lambda t, k: {"route": "chat", "facts": []},
                 today=True)
    assert [x["reply"] for x in got["turns"]] == ["reply 1", "reply 2"] and got["turns"][0]["head"] == ""
    assert not any("Mood:" in p or "They seem:" in p for p in f.prompts) and "reply 1" in f.prompts[1]
