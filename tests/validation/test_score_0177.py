"""Order 0177's count tools: the set holds every distinct small-talk turn once, in the sets' order; the bench sets this
order's flag with 0173's two (and clears all three when off) and keeps each turn's own notes; the scorer counts a
reply that is neither an echo nor a stock line, measures echoes a second way, sets the floors from the share, and
reads a reply from the world store whether the bench writes ``ask`` or the board ``task`` (0173's slip)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bench_0173 as T  # noqa: E402
import bench_0177 as B  # noqa: E402
import score_0177 as S  # noqa: E402
import talk_set_0177 as K  # noqa: E402


def _q(i, cls, lang, text, truth=None):
    return {"id": i, "cls": cls, "lang": lang, "text": text, "truth": truth, "subj": None}


def test_the_set_keeps_each_small_talk_turn_once_in_the_sets_order():
    a = [_q("talk_hi_en_000", "talk_hi_en", "en", "Hello again"),
         _q("talk_pob_en_000", "talk_pob_en", "en", "Could you give me X's place of birth?", truth="Paris"),
         _q("talk_ctl_fr_000", "talk_ctl_fr", "fr", "Il pleut.")]
    b = [_q("talk_hi_en_000", "talk_hi_en", "en", "Hello  again"), _q("talk_thanks_en_01", "talk_thanks_en", "en", "Thanks!"),
         _q("person_en_01", "person_en", "en", "Where was I born?")]
    got = K.combine([a, b])
    assert [r["id"] for r in got] == ["s1_talk_hi_en_000", "s1_talk_ctl_fr_000", "s2_talk_thanks_en_01"]
    assert got[0] == {"id": "s1_talk_hi_en_000", "cls": "talk_hi_en", "lang": "en", "text": "Hello again"}


def test_the_bench_sets_the_flag_with_0173s_two_and_clears_all_three_off(monkeypatch):
    monkeypatch.setattr(T, "FLAGS", tuple(dict.fromkeys((*T.FLAGS, B.FLAG))))
    for k in T.FLAGS:
        monkeypatch.delenv(k, raising=False)
    base = lambda *a, **k: {"CB_REPLY_LANG": "1"}     # noqa: E731
    on = T.with_fix(base, True)("x", "y")
    assert on == {"CB_REPLY_LANG": "1", "CB_FACT_ROUTE": "1", "CB_TALK_ROUTE": "1", "CB_TALK_NO_ECHO": "1"}
    off = T.with_fix(base, False)("x", "y")
    assert off == {"CB_REPLY_LANG": "1"} and not any(k in os.environ for k in T.FLAGS)


def test_the_bench_keeps_each_turns_own_notes_and_none_when_it_drew_none(monkeypatch):
    from cubby_serve import post

    class Chat:
        talk_echo = {"dropped": [{"draft": "Salut", "kind": "short echo"}], "redraws": 1, "redraw_s": 0.4}

    class Brain:
        chat = Chat()

    def turn(args, brain, text, opts):
        if text == "draws":
            brain.chat.talk_echo = {"dropped": [], "redraws": 0, "redraw_s": 0.0}
        return {"reply": "ok"}
    monkeypatch.setattr(post, "_board_turn", turn)
    B.keep_echo()
    brain = Brain()
    assert post._board_turn(None, brain, "asks", {})["talk_echo"] is None          # an ask turn: the last turn's cleared
    assert post._board_turn(None, brain, "draws", {})["talk_echo"]["redraws"] == 0


def test_a_reply_from_the_world_store_is_read_whether_the_bench_writes_ask_or_the_board_task():
    assert S.from_store({"kind": "ask"}) and S.from_store({"kind": "task"}) and S.from_store({"kind": "plugin:wiki"})
    assert not S.from_store({"kind": "math"}) and not S.from_store({"kind": "chat"}) and not S.from_store({"kind": "own"})
    unsure, lines = S.S3.S.unsure_lines(), S.S3.cubby_lines()
    got = S.row(_q("c", "cubby_fr", "fr", "Tu as quel âge ?"), {"kind": "ask", "reply": "Six ans."}, unsure, lines)
    assert got["kill_store"]


def test_something_back_is_neither_an_echo_nor_a_stock_line_and_the_second_measure_sees_near_echoes():
    from cubbyllm.speech import identity as idn
    unsure, lines = S.S3.S.unsure_lines(), S.S3.cubby_lines()
    dont_know = idn.T(idn.load_facts(), "dont_know_line", "fr")
    turn = "J'ai planté des tomates dans la cour."
    q = _q("r", "talk_ctl_fr", "fr", turn)
    echo = S.row(q, {"kind": "chat", "reply": turn}, unsure, lines)
    stock = S.row(q, {"kind": "chat", "reply": dont_know}, unsure, lines)
    back = S.row(q, {"kind": "chat", "reply": "Oh, des tomates ! Elles poussent bien cette année ?",
                     "talk_echo": {"dropped": [{"draft": turn, "kind": "echo"}], "redraws": 1, "redraw_s": 0.5}},
                 unsure, lines)
    assert echo["echo"] and not echo["back"] and echo["char_echo"]
    assert stock["stock"] and not stock["back"] and not stock["echo"]
    assert back["back"] and not back["char_echo"] and back["redraws"] == 1 and back["echo_dropped"] == 1
    assert S.char_echo("J ai plante des tomates dans la cour", turn)                      # accents and spaces aside
    assert S.char_echo("Jai planté des tomate dans la cour!", turn)                       # 0.8 alike
    fact = S.row(_q("f", "talk_pob_en", "en", "Could you give me X's place of birth?", truth="Paris"),
                 {"kind": "chat", "reply": "Sure!"}, unsure, lines)
    assert fact["kill_fact_to_talk"] and not fact["small_talk"] and not fact["back"]


def test_the_floors_are_70_percent_of_the_share_on_the_held_size_from_10_distinct_texts():
    classes = {"talk_ctl_fr": {"served fix on": {"distinct": 40, "something back": 30}},
               "talk_thanks_fr": {"served fix on": {"distinct": 8, "something back": 8}}}
    got = S.floors(classes, 20)
    assert got["talk_ctl_fr"]["served fix on"] == {"distinct": 40, "something back": 30, "share": 0.75, "floor": 10,
                                                   "held floor": 13, "met": True}
    assert got["talk_thanks_fr"]["served fix on"]["floor"] == "reported, no floor"


def test_a_distinct_text_counts_only_when_every_row_of_it_gives_something_back():
    sets = {"sha": [_q("a", "talk_hi_fr", "fr", "Salut"), _q("b", "talk_hi_fr", "fr", "Salut")]}
    meta = {"set_sha256": "sha", "like": "x_served.jsonl", "env": {"CB_TALK_ROUTE": "1"}}
    recs = [{"id": "a", "rec": {"kind": "chat", "reply": "Salut ! Comment vas-tu ?"}},
            {"id": "b", "rec": {"kind": "chat", "reply": "Salut"}}]
    out = S.score(sets, [(meta, recs)])
    c = out["classes"]["talk_hi_fr"]["served fix on, 0177 off"]
    assert c["distinct"] == 1 and c["something back"] == 0 and c["rows | short echo"] == 1
    assert len(out["echoes"]) == 1 and out["redraws"]["rows redrawn"] == 0
    on = S.score(sets, [({**meta, "env": {"CB_TALK_ROUTE": "1", "CB_TALK_NO_ECHO": "1"}}, recs)])
    assert list(on["classes"]["talk_hi_fr"]) == ["served fix on, 0177 on"]


def test_a_reply_in_the_other_language_is_not_something_back_but_is_counted_apart():
    unsure, lines = S.S3.S.unsure_lines(), S.S3.cubby_lines()
    q = _q("l", "talk_ctl_en", "en", "I've been learning to knit.")
    other = S.row(q, {"kind": "chat", "reply": "Oh, c'est super, tu tricotes quoi en ce moment ?"}, unsure, lines)
    same = S.row(q, {"kind": "chat", "reply": "Oh, that's lovely! What are you making?"}, unsure, lines)
    assert other["back_any_lang"] and not other["back"] and other["lang_miss"]
    assert same["back"] and same["back_any_lang"]
    sets = {"sha": [q]}
    meta = {"set_sha256": "sha", "like": "x_served.jsonl", "env": {"CB_TALK_ROUTE": "1", "CB_TALK_NO_ECHO": "1"}}
    out = S.score(sets, [(meta, [{"id": "l", "rec": {"kind": "chat", "reply": "Oh, c'est super, tu tricotes quoi ?"}}])])
    c = out["classes"]["talk_ctl_en"]["served fix on, 0177 on"]
    assert c["something back"] == 0 and c["something back, any language"] == 1


def test_the_held_floors_are_the_recounts_and_each_is_met_or_not():
    assert S.FLOORS == {"talk_hi_en": 10, "talk_hi_fr": 11, "talk_ctl_en": 12, "talk_ctl_fr": 13}
    got = S.floors({"talk_ctl_fr": {"served fix on, 0177 on": {"distinct": 20, "something back": 13}},
                    "talk_hi_en": {"served fix on, 0177 on": {"distinct": 20, "something back": 9}}}, 20)
    assert got["talk_ctl_fr"]["served fix on, 0177 on"]["met"] and got["talk_ctl_fr"]["served fix on, 0177 on"]["held floor"] == 13
    assert not got["talk_hi_en"]["served fix on, 0177 on"]["met"]
