"""Order 0079's learning curve: the arms nest and are drawn by conversation for each language, the replay's quotas
keep each family's share and add up, and the board's turns run as one conversation with every earlier turn above."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT / "validation" / "sft", ROOT / "validation"):
    sys.path.insert(0, str(p))

import curve_0079 as C  # noqa: E402
import curve_board_0079 as B  # noqa: E402


def _rows(lang, convs, turns=3):
    return [{"id": f"chat-c{lang}:{i:05d}:{k}", "lang": lang} for i in range(convs) for k in range(turns)]


def test_arms_nest_by_conversation_and_language():
    rows = _rows("en", 37) + _rows("fr", 9)
    arms = C.draw(rows)
    q, h, a = (set(arms[x]) for x in "QHA")
    assert q < h < a and len(a) == 46
    assert sum(c.startswith("cen") for c in q) == 37 // 4 and sum(c.startswith("cfr") for c in q) == 9 // 4
    assert sum(c.startswith("cen") for c in h) == 37 // 2 and sum(c.startswith("cfr") for c in h) == 9 // 2
    assert C.draw(list(reversed(rows))) == arms                       # the order of the rows changes nothing
    assert C.conv_id({"id": "chat-c0079f:00012:7"}) == "c0079f:00012"


def test_replay_quotas_keep_shares():
    got = C.quotas({"a": 600, "b": 300, "c": 100}, 40)
    assert got == {"a": 24, "b": 12, "c": 4}
    odd = C.quotas({"a": 1, "b": 1, "c": 1}, 2)
    assert sum(odd.values()) == 2 and odd == {"a": 1, "b": 1, "c": 0}


class Fake:
    def __init__(self):
        self.prompts = []

    def emit(self, prompt, max_new_tokens=24, system=None, context=None, **kw):
        if context == "talk":
            return "gratitude — trust"
        from cubbyllm.emit import talk_format
        self.prompts.append(talk_format.render("", context))
        return f"reply {len(self.prompts)}"


def test_board_turns_are_one_conversation(monkeypatch):
    for k, v in B.FLAGS.items():                                     # restored after the test
        monkeypatch.setenv(k, v)
    f = Fake()
    got = B.converse(f)
    assert [t["reply"] for t in got] == ["reply 1", "reply 2", "reply 3"] and got[0]["seems"] == "gratitude"
    last = f.prompts[-1]
    assert "They seem: gratitude" in last and last.startswith("Mood: ")
    assert "Cubby: reply 1\nUser: " + B.TURNS[1] + "\nCubby: reply 2\nUser: thanks\nCubby:" in last
