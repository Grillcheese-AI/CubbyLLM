"""Order 0104's served mode on a fixed fake seat: four given drafts, each one's verdict with its reason, the chooser's
order and pick, the seeds fixed, the conversation going on with the reply spoken."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    sys.path.insert(0, str(p))

from validation.sft import served_0104 as V  # noqa: E402

DRAFTS = ["I'm glad you asked, I like quiet mornings.", "I am a person who loves tea.",
          "I'm glad you asked, I like quiet mornings.", "Mornings are lovely, and yours sounds calm."]


class Fake:
    def __init__(self):
        self.seeds, self.contexts = [], []
        self.last = {}

    def emit(self, prompt, max_new_tokens=24, system=None, context=None, **kw):
        return "joy — trust"                                     # the seat's read of the user's emotion

    def emit_samples(self, prompt, n, max_new_tokens=64, system=None, temperature=0.7, seed=None, context=None, **kw):
        self.seeds.append(seed)
        self.contexts.append(context)
        self.last = {"hits": [False] * n}
        return list(DRAFTS[:n])


def test_a_turn_as_served_keeps_every_draft_and_verdict(monkeypatch):
    for k, v in V.flags("rows").items():
        monkeypatch.setenv(k, v)
    f = Fake()
    conv = {"id": "d01", "lang": "en", "users": ["what do you like?", "thanks"]}
    got = V.play(f, conv, lambda text, kept: {"route": "chat", "facts": []}, seed=1)
    t = got["turns"]
    assert len(t) == 2 and f.seeds == [100_001, 100_002]
    assert t[0]["drawn"] == DRAFTS and [d["text"] for d in t[0]["drafts"]] == DRAFTS
    why = {d["text"]: d["why"] for d in t[0]["drafts"]}
    assert why[DRAFTS[1]] and why[DRAFTS[1]].startswith("guard: self")           # "I am a person": the record refuses
    assert why[DRAFTS[0]] is None and why[DRAFTS[3]] is None
    assert t[0]["pick"] == t[0]["offered"][0] and t[0]["pick"] in (DRAFTS[0], DRAFTS[3])
    assert [s["text"] for s in t[0]["scores"]] == t[0]["offered"] and any(s["safe"] for s in t[0]["scores"])
    assert DRAFTS[1] not in t[0]["offered"] and t[0]["spoke_safe"] is False
    assert any(t[0]["reply"] in str(x) for x in f.contexts[1]["turns"])            # turn 2 sees the reply spoken


def test_the_flags_are_the_presets_over_the_prompt():
    rows, today = V.flags("rows"), V.flags("today")
    assert rows["CB_TALK_CHECKED"] == "1" and rows["CB_TALK_CAP"] == "1" and rows["CB_CUBBY_RECORD"] == "1"
    assert rows["CB_TALK_FORMAT"] == "2" and "CB_TALK_FORMAT" not in today and today["CB_TALK_CHECKED"] == "1"


def test_the_dev_set_reads_in_order(tmp_path):
    import json
    p = tmp_path / "dev_set.jsonl"
    p.write_text(json.dumps({"id": "d02", "lang": "fr", "turns": [{"n": 2, "text": "deux", "tags": ["thanks"]},
                                                                {"n": 1, "text": "un", "tags": ["short"]}]}) + "\n",
                 encoding="utf-8")
    assert V.conversations("dev", p) == [{"id": "d02", "lang": "fr", "users": ["un", "deux"],
                                          "tags": [["short"], ["thanks"]]}]
