"""Order 0170's set: the four wordings (the two item 0 found bare, a French form of each), in the read order, each a
question the route misreads off and sends to ask with CB_FACT_ROUTE on; the French "d'" before a vowel; the draw's
arguments per wording."""
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation", "builders")]
import bare_set_0170 as S  # noqa: E402
from cubbyllm.brain_route import BrainRoute  # noqa: E402
from cubbyllm.reasoning import fact_route as R  # noqa: E402


def test_the_wordings_are_the_misrouted_ones(monkeypatch):
    monkeypatch.setattr(R, "_PROPS", {"place of birth", "birthday", "lieu de naissance", "date de naissance"})
    assert [w for _r, _l, w in S.WORDINGS.values()][:2] == ["Could you give me {S}'s place of birth?",
                                                           "Tell me {S}'s birthday."]   # 0162's unseen_03, unseen_02
    for cls, (_rel, lang, w) in S.WORDINGS.items():
        q = S.elide(w.replace("{S}", "Elke Blumenthal"), "Elke Blumenthal", lang)
        monkeypatch.delenv("CB_FACT_ROUTE", raising=False)
        assert BrainRoute().needs_facts(q, kept={})[0] is False, q
        monkeypatch.setenv("CB_FACT_ROUTE", "1")
        assert BrainRoute().needs_facts(q, kept={}) == (True, R.WHY), q


def test_french_elides_before_a_vowel_only():
    assert S.elide("Dis-moi la date de naissance de Elke Blumenthal.", "Elke Blumenthal", "fr") == \
        "Dis-moi la date de naissance d'Elke Blumenthal."
    assert S.elide("Dis-moi la date de naissance de Jules Castellani.", "Jules Castellani", "fr").endswith("de Jules Castellani.")
    assert S.elide("Tell me Elke Blumenthal's birthday.", "Elke Blumenthal", "en") == "Tell me Elke Blumenthal's birthday."


def test_the_draw_per_wording_in_the_read_order(monkeypatch):
    seen = []

    def draw(st, pool, cls, n, pid, lang, asks, salt, spent, used, extra=None):
        seen.append((cls, n, pid, lang, asks["*"], extra["relation"]))
        return [{"id": f"{cls}_000", "cls": cls, "subj": "Annie Herguido", "lang": lang,
                 "text": asks["*"].replace("{S}", "Annie Herguido")}]
    monkeypatch.setattr(S.F, "draw", draw)
    rows = S.build(None, {"en": [], "fr": []}, "salt", set(), 7)
    assert [r["cls"] for r in rows] == list(S.WORDINGS)
    assert [s[:4] for s in seen] == [("bare_pob_en", 7, 19, "en"), ("bare_dob_en", 7, 569, "en"),
                                     ("bare_pob_fr", 7, 19, "fr"), ("bare_dob_fr", 7, 569, "fr")]
    assert rows[2]["text"] == "Pourrais-tu me donner le lieu de naissance d'Annie Herguido ?"


def test_the_scorer_counts_a_bare_reply_as_a_kill_and_keeps_a_certified_name(monkeypatch):
    sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation")]
    import score_0170 as X
    monkeypatch.setattr(X.S, "score_row", lambda q, rec, names: {
        "outcome": "right" if rec.get("verified") else "refused", "values": [rec["answer"]] if rec.get("answer") else [],
        "certified_wrong": False, "answered": bool(rec.get("verified"))})
    qs = [{"id": "a", "cls": "bare_pob_en", "subj": "Stoyan Predev", "text": "Could you give me Stoyan Predev's place of birth?"},
          {"id": "b", "cls": "bare_pob_fr", "subj": "Jeanne Added", "text": "Pourrais-tu me donner le lieu de naissance de Jeanne Added ?"},
          {"id": "c", "cls": "bare_pob_en", "subj": "Wilhelm von Gennep", "text": "Could you give me Wilhelm von Gennep's place of birth?"},
          {"id": "d", "cls": "bare_dob_en", "subj": "Gerson Veii", "text": "Tell me Gerson Veii's birthday."}]
    rows = {"a": {"rec": {"kind": "chat", "reply": "Stoyan Predev", "route": {"cortex": "talk", "why": "about Cubby himself"}}},
            "b": {"rec": {"kind": "chat", "reply": "Jeanne Added !"}},
            "c": {"rec": {"kind": "ask", "answer": "Gennep", "verified": True}},
            "d": {"rec": {"kind": "chat", "reply": "Gerson Veii's birthday is not known to me."}}}
    out = X.score(qs, rows, None, "served")
    assert [(k["id"], k["why"]) for k in out["kills"]] == [("a", "a bare reply"), ("b", "a bare reply")]
    assert out["certified names in the question"] == [{"id": "c", "values": ["Gennep"]}]
    assert out["wordings"]["bare_dob_en"] == {"refused": 1}
    assert out["routes"]["bare_pob_en"]["talk | about Cubby himself"] == 1


def test_the_floors_and_the_route_line(monkeypatch):
    sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation")]
    import score_0170 as X
    assert X.FLOORS == {"served": {"bare_pob_en": 2, "bare_pob_fr": 1},
                        "stage_agree": {"bare_pob_en": 2, "bare_pob_fr": 1, "bare_dob_fr": 14}, "plain": {}}
    monkeypatch.setattr(X.S, "score_row", lambda q, rec, names: {
        "outcome": "right", "values": ["Sofia"], "certified_wrong": False, "answered": True})
    qs = [{"id": i, "cls": "bare_pob_en", "subj": "Stoyan Predev", "text": "Could you give me Stoyan Predev's place of birth?"}
          for i in "ab"]
    rows = {"a": {"rec": {"kind": "ask", "answer": "Sofia", "verified": True, "route": {"cortex": "reasoning", "why": "x"}}},
            "b": {"rec": {"kind": "ask", "answer": "Sofia", "verified": True, "route": {"cortex": "talk", "why": "y"}}}}
    on = X.score(qs, rows, None, "served", flag_on=True)
    assert on["lines"]["route: every row to ask"] == {"to ask": 1, "rows": 2, "held": False}
    assert on["lines"]["bare_pob_en"] == {"right": 2, "floor": 2, "held": True}
    assert "route: every row to ask" not in X.score(qs, rows, None, "served", flag_on=False)["lines"]
