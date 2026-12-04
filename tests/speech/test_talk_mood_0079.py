"""Order 0079's learning curve: serving sends the Mood, Shade and They seem lines the drafted rows carry, only under
CB_TALK_FORMAT=2 with CB_TALK_MOOD=1; off, the talk context is what it was."""
from cubbyllm.affect import mood
from cubbyllm.emit import talk_format
from cubbyllm.speech import chat
from cubbyllm.speech.identity import load_facts


class Echo:
    def emit(self, prompt, max_new_tokens=768, system=None, **kw):
        return "Sounds good."


def _chat():
    c = chat.CubbyChat(Echo(), load_facts())
    c.nudge("I finally finished the marathon, I'm so happy!")
    return c


def test_off_the_context_is_unchanged(monkeypatch):
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    monkeypatch.delenv("CB_TALK_MOOD", raising=False)
    ctx = _chat().talk_context("What a day.", "en")
    assert not {"mood", "shade", "seems"} & set(ctx)
    monkeypatch.setenv("CB_TALK_MOOD", "1")
    monkeypatch.setenv("CB_TALK_FORMAT", "1")
    assert not {"mood", "shade", "seems"} & set(_chat().talk_context("What a day.", "en"))


def test_on_the_lines_are_the_rows_lines(monkeypatch):
    monkeypatch.setenv("CB_TALK_FORMAT", "2")
    monkeypatch.setenv("CB_TALK_MOOD", "1")
    c = _chat()
    c.signals = dict(c.signals, emotion_label="Joy")
    ctx = c.talk_context("What a day.", "en")
    sc = mood.scales(c.chem)
    assert ctx["mood"] == sc and ctx["shade"] == mood.shade(sc) and ctx["seems"] == "joy"
    text = talk_format.render("", ctx)
    assert mood.line(sc) in text and "\nShade: " in text and "\nThey seem: joy\n" in text
    assert text.endswith("User: What a day.\nCubby:")
    c.signals = dict(c.signals, emotion_label="ecstatic, maybe")      # not a GoEmotions label: neutral, never guessed
    assert c.talk_context("What a day.", "en")["seems"] == "neutral"
