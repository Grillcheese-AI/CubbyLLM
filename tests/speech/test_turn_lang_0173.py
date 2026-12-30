"""Order 0173, item 2 (CB_TALK_ROUTE): the turn's language read by its characters, its names taken out, so a refusal
and a talk reply are said in the turn's language; the ask loop's refusal on the board door carries the line; off,
`guess_lang` as before."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "validation" / "builders")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cubbyllm.speech import reply_lang, turn_lang as L  # noqa: E402
from cubbyllm.speech.identity import T, guess_lang, load_facts  # noqa: E402

SHORT = {"À plus !": "fr", "Bonne nuit": "fr", "Re-bonjour": "fr", "Bon matin": "fr", "Good night, Cubby.": "en",
         "See you!": "en", "Who was Désiré Dihau?": "en", "Quand est né Émile Zola ?": "fr"}


def test_the_short_turns_guess_lang_misread_are_read_by_their_characters():
    assert {t: guess_lang(t) for t in list(SHORT)[:4]} == dict.fromkeys(list(SHORT)[:4], "en")   # item 0's misses
    assert guess_lang("Who was Désiré Dihau?") == "fr"                       # a name's accent, an English question
    for t, lang in SHORT.items():
        assert L.read(t) == lang, t


def test_on_0171s_talk_set_every_turn_is_read_in_its_language():
    import talk_set_0171 as S                            # the count before the freeze: not in the table's text
    for lang in ("en", "fr"):
        for t in S.CONTROL[lang] + S.GREETINGS[lang]:
            assert L.read(t) == lang, t


def test_off_it_is_guess_lang_and_on_it_reads(monkeypatch):
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    for t in SHORT:
        assert L.of(t) == guess_lang(t)
    monkeypatch.setenv("CB_TALK_ROUTE", "1")
    assert [L.of(t) for t in SHORT] == list(SHORT.values())


def test_names_are_taken_out_before_the_reading():
    assert L.names_out("Good night, Cubby.") == "Good night,"
    assert L.names_out("Who was Désiré Dihau?") == "Who was"
    assert L.names_out("Cubby") == "Cubby"                                   # nothing left: the whole turn


def test_the_table_is_the_builders_and_names_its_sources():
    import turn_lang_0173 as B
    t = json.loads(L.TABLE.read_text(encoding="utf-8"))
    assert set(t["sources"]) == set(B.SOURCES) and t["n"] == B.N == 4
    assert "talk_set_0171" not in json.dumps(t["sources"])
    s = "Bonne nuit, à demain !"
    assert list(L.grams(s)) == list(B.grams(s))


def test_a_refusal_on_the_board_door_carries_the_line_in_the_turns_language(monkeypatch):
    f = load_facts()
    rec = lambda q: {"question": q, "answer": None, "verified": False}      # noqa: E731
    monkeypatch.delenv("CB_REPLY_LANG", raising=False)
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    r = rec("Bonne nuit")
    reply_lang.keep(r)
    assert "reply" not in r                                                  # off: the board's own line, as before
    monkeypatch.setenv("CB_TALK_ROUTE", "1")
    for q, lang in (("Bonne nuit", "fr"), ("À plus !", "fr"), ("Who was Désiré Dihau?", "en")):
        r = rec(q)
        reply_lang.keep(r)
        assert r["reply"] == T(f, "dont_know_line", lang) and r["dont_know"] and "lang" not in r, q
    answered = {"question": "Bonne nuit", "answer": "x", "reply": "x"}
    reply_lang.keep(answered)
    assert answered["reply"] == "x"                                          # only a refusal with no line


def test_the_talk_reply_and_its_refusal_follow_the_reading(monkeypatch):
    from cubbyllm.reasoning import claim_say
    f = load_facts()
    monkeypatch.setenv("CB_TALK_ROUTE", "1")
    assert claim_say.dont_know_for({}, f, "Bonne nuit", None) == T(f, "dont_know_line", "fr")
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    assert claim_say.dont_know_for({}, f, "Bonne nuit", None) == T(f, "dont_know_line", "en")


SITES = ("cubbyllm.reasoning.ask_self", "cubbyllm.reasoning.web_report_answer", "cubbyllm.reasoning.worlds_agree",
         "cubbyllm.speech.monologue", "cubbyllm.worlds.request_world", "cubbyllm.worlds.wiki_loose_dates",
         "cubbyllm.worlds.year_worlds_say", "cubby_serve.link_turn")


def test_under_the_flag_every_line_reads_the_turn_by_its_characters(monkeypatch):
    """0166's reader read an accented name as French: "Tell me Aimé Lievens's birthday." got the French line (the
    count before the freeze, and 0171's flags-off read). Under the flag it reads what is left by characters; off, as
    before. Every other place that picks a line's language goes through `turn_lang.of` (off: `guess_lang` itself)."""
    import importlib
    import inspect
    from cubbyllm.speech import reply_lang as R
    t = "Tell me Aimé Lievens's birthday."
    monkeypatch.delenv("CB_TALK_ROUTE", raising=False)
    assert R.read(t, ["Lievens"]) == "fr"                # off: as before (the defect)
    monkeypatch.setenv("CB_TALK_ROUTE", "1")
    assert R.read(t, ["Lievens"]) == "en" and R.read("Quel est le lieu de naissance de Désiré Dihau ?", []) == "fr"
    for m in SITES:
        assert "turn_lang import of as guess_lang" in inspect.getsource(importlib.import_module(m)), m
    assert "turn_lang.of(user_text)" in inspect.getsource(importlib.import_module("cubbyllm.brain_memory"))
