"""Order 0181 (CB_DATE_ASK_WORDINGS=1): the seven everyday date wordings, read by a table of their own.

On: each is read as the question it is (the relation, the subject, the tense) and goes the restate's way, the store
alone giving the date; a second-person subject is never taken; « d' » only before a vowel or a mute h. Off: nothing is
read, the table is never built, and the loop and the time check are as before (`ask.py`'s restate line and
`ask_memory._time_check`, each edited in place). The everyday table, which 0173's talk route reads, does not move.

Made cases only, on subjects from spent sets (Cowork, 2026-12-30 15:32), every one from 0165's acceptance set
(`slot_0165/acceptance`, spent) with the date it holds there:
  Jessica Tandy b. 1909-06-07, Yoshiharu Habu b. 1970-09-27, Walter Burkert d. 2015-03-11, Michael Ventris d.
  1956-09-06, Ernesto Cardenal d. 2020-03-01, Mary Watson Whitney d. 1921-01-20, Angel De Cora d. 1919-02-06,
  Greta Gerwig b. 1983-08-04, Blanche Sweet b. 1896-06-18, Anthony Fauci b. 1940-12-24, Hilary Hahn b. 1979-11-27.
"""
from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace as NS

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "tests" / "worlds", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import date_ask_wordings as DW  # noqa: E402
from cubbyllm.reasoning.ask_memory import AskMemory  # noqa: E402
from cubbyllm.reasoning.everyday import EverydayForms, everyday_forms  # noqa: E402
from cubbyllm.reasoning.planner import Triple  # noqa: E402

FLAGS = ("CB_DATE_ASK_WORDINGS", "CB_EVENT_WORDINGS", "CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")
BIRTH = {"Jessica Tandy": "1909-06-07", "Yoshiharu Habu": "1970-09-27", "Greta Gerwig": "1983-08-04",
         "Blanche Sweet": "1896-06-18", "Anthony Fauci": "1940-12-24", "Hilary Hahn": "1979-11-27"}
DEATH = {"Walter Burkert": "2015-03-11", "Michael Ventris": "1956-09-06", "Ernesto Cardenal": "2020-03-01",
         "Mary Watson Whitney": "1921-01-20", "Angel De Cora": "1919-02-06"}
# (the question, its relation, its subject, the tense it is filed under): each of the seven, both genders where marked
MADE = [("Quelle était la date de naissance de Jessica Tandy ?", "date of birth", "Jessica Tandy", "noun"),
        ("Quelle est la date de naissance de Yoshiharu Habu ?", "date of birth", "Yoshiharu Habu", "noun"),
        ("Quelle était la date de décès de Walter Burkert ?", "date of death", "Walter Burkert", "noun"),
        ("Quelle est la date de décès de Michael Ventris ?", "date of death", "Michael Ventris", "noun"),
        ("Quand est décédé Ernesto Cardenal ?", "date of death", "Ernesto Cardenal", "past"),
        ("Quand est décédée Mary Watson Whitney ?", "date of death", "Mary Watson Whitney", "past"),
        ("Quelle date de naissance donnes-tu pour Greta Gerwig ?", "date of birth", "Greta Gerwig", "noun"),
        ("Do you know Blanche Sweet's date of birth?", "date of birth", "Blanche Sweet", "noun")]
ELIDED = [("Quelle était la date de décès d'Ernesto Cardenal ?", "date of death", "Ernesto Cardenal"),
          ("Quelle est la date de décès d'Angel De Cora ?", "date of death", "Angel De Cora"),
          ("Quelle est la date de naissance d'Anthony Fauci ?", "date of birth", "Anthony Fauci"),
          ("Quelle était la date de naissance d'Hilary Hahn ?", "date of birth", "Hilary Hahn")]
# the typographic apostrophe read as the straight one (Cowork, 16:05), in this table only
TYPO = [("Quelle était la date de décès d’Ernesto Cardenal ?", "date of death", "Ernesto Cardenal"),
        ("Do you know Blanche Sweet’s date of birth?", "date of birth", "Blanche Sweet")]
SECOND = ["Quelle date de naissance donnes-tu pour toi ?", "Quelle est la date de naissance de ta mère ?",
          "Quelle était la date de décès de ton grand-père ?", "Quelle est la date de naissance de vous ?",
          "Do you know your mother's date of birth?", "Quand est décédé votre père ?"]
# the order's controls, and two neighbours left out (Q3): none is this table's
CONTROLS = ["Où est-ce que Jessica Tandy est née ?", "When was Walter Burkert dead?", "When did Walter Burkert die?",
            "En quelle année est née Jessica Tandy ?", "En quelle année est né Yoshiharu Habu ?",
            "Do you know Walter Burkert's date of death?", "Quelle date de décès donnes-tu pour Walter Burkert ?",
            "Quelle est la capitale de l’Italie ?"]


# the property table's two dates as 0160's tests make them (no data folder needed)
TABLE = {"properties": {
    "P569": {"label": {"en": "date of birth", "fr": "date de naissance"}, "aliases": {"en": ["birth date", "born on"]}},
    "P570": {"label": {"en": "date of death", "fr": "date de mort"},
             "aliases": {"en": ["death date", "death", "dead"], "fr": ["date de décès", "décès"]}}}}


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    import json
    from cubbyllm.reasoning import event_wordings, statement_time
    from cubbyllm.sources import wikidata_aliases
    for f in FLAGS:
        monkeypatch.delenv(f, raising=False)
    monkeypatch.setattr(DW, "_FORMS", None)
    (tmp_path / "props.json").write_text(json.dumps(TABLE), encoding="utf-8")
    monkeypatch.setattr(wikidata_aliases, "PROPERTY_TABLE", tmp_path / "props.json")
    monkeypatch.setattr(statement_time, "_FR_WORDS", None)
    monkeypatch.setattr(event_wordings, "_NAMES", None)
    monkeypatch.setattr(event_wordings, "_VOCAB", None)


def test_off_nothing_is_read_and_the_table_is_never_built():
    for q, *_ in MADE + ELIDED + TYPO:
        assert DW.restate(q) is None and DW.tense(q) is None, q
    assert DW._FORMS is None


def test_on_each_wording_is_read_as_the_question_it_is(monkeypatch):
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    for q, rel, subj, tense in MADE:
        assert DW.restate(q) == (f"What is the {rel} of {subj}?", rel, subj), q
        assert DW.tense(q) == tense, q


def test_the_elision_before_a_vowel_or_a_mute_h_only(monkeypatch):
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    for q, rel, subj in ELIDED:
        assert DW.restate(q) == (f"What is the {rel} of {subj}?", rel, subj), q
    assert DW.restate("Quelle est la date de naissance d'Greta Gerwig ?") is None       # not French: no elision there
    assert DW.restate("Quelle est la date de naissance du Roi Lear ?")[2] == "Roi Lear"   # the other articles stay


def test_the_typographic_apostrophe_is_read_as_the_straight_one(monkeypatch):
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    for q, rel, subj in TYPO:
        assert DW.restate(q) == (f"What is the {rel} of {subj}?", rel, subj) and DW.tense(q) == "noun", q
    assert DW.restate("Quelle est la date de naissance d’Greta Gerwig ?") is None    # before a consonant, as with '
    assert DW.restate("Quelle date de naissance donnes-tu pour t’amie ?") is None    # Cubby's turn, as with '
    ev = EverydayForms(everyday_forms(templates=""))                                       # EVERYDAY stays as it is
    assert ev.restate("Quelle est la capitale de l’Italie ?")[2] == "l’Italie"


def test_a_second_person_subject_is_never_taken(monkeypatch):
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    for q in SECOND:
        assert DW.restate(q) is None and DW.tense(q) is None, q


def test_the_everyday_table_and_the_controls_do_not_move(monkeypatch):
    off = everyday_forms(templates="")
    ev_off = EverydayForms(off)
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    assert everyday_forms(templates="") == off                   # 0173's talk route reads this table: unchanged
    ev_on = EverydayForms(everyday_forms(templates=""))
    for q in CONTROLS:
        assert DW.restate(q) is None and DW.tense(q) is None, q
        assert ev_on.restate(q) == ev_off.restate(q), q


def why(question: str, rel: str, value: str):
    """The loop's time check on one made fact (as 0160's tests ask it)."""
    loop = AskMemory.__new__(AskMemory)
    loop._forms, loop.world, loop._everyday = None, NS(times={}), EverydayForms(everyday_forms(templates=""))
    subj = next(s for _q, r, s, _t in MADE + [(*e, None) for e in ELIDED] if _q == question)
    h = NS(triple=Triple(value, rel, subj.lower()), fact=f"{value} is the {rel} of {subj}")
    return loop._time_check(question, NS(result=NS(trace=[h])))


@pytest.mark.parametrize("tier", [False, True])
def test_the_time_check_reads_the_filing_on_and_is_as_before_off(monkeypatch, tier):
    if tier:                                                     # stage's tense flags
        monkeypatch.setenv("CB_STATEMENT_TIME", "1")
        monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    dates, real = {**BIRTH, **DEATH}, DW.tense
    before = {q: why(q, rel, dates[s]) for q, rel, s, _t in MADE}
    # refused today: "do" read as the present (0160's noun reading takes it, in stage), and « est » as the present
    assert bool(before["Do you know Blanche Sweet's date of birth?"]) is not tier
    assert bool(before["Quand est décédé Ernesto Cardenal ?"]) is tier
    assert bool(before["Quand est décédée Mary Watson Whitney ?"]) is tier
    monkeypatch.setattr(DW, "tense", lambda q: None)                         # the line as it was: no filing read
    assert {q: why(q, rel, dates[s]) for q, rel, s, _t in MADE} == before    # off, the edited line is a no-op
    monkeypatch.setattr(DW, "tense", real)
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    for q, rel, s, _t in MADE:
        assert why(q, rel, dates[s]) is None, q
    assert why("Quand est décédée Mary Watson Whitney ?", "date of death", "2999-01-01")   # the past, set to come: refused


class Dates:
    """An online source stand-in holding the made subjects' dates, and naming each relation by its own label."""
    name = "wikidata"

    def facts(self, entity, relations=None, qid=None, asker=None, classes=False):
        e = {k.lower(): k for k in {**BIRTH, **DEATH}}.get((entity or "").lower())
        out = [Triple(obj=BIRTH[e], rel="date of birth", subj=e)] if e in BIRTH else []
        out += [Triple(obj=DEATH[e], rel="date of death", subj=e)] if e in DEATH else []
        return [t for t in out if not relations or t.rel in relations]

    def relations(self, wording):
        return [wording.lower()] if wording.lower() in ("date of birth", "date of death") else []


class NoModel:
    def emit(self, prompt, max_new_tokens=300, **kw):
        return "no plan\n"


def loop():
    from cubbyllm.reasoning.ask import AskLoop
    from cubbyllm.worlds.base import FactStore
    from test_books import exact_vm
    return AskLoop(NoModel(), world=FactStore([]), source=Dates(), lexicon=False, run_fn=exact_vm(), everyday=True)


def ask(q):
    """The loop's record without what the clock or a running count writes: its wall time, time stamp and id, the
    graph's ids (its summary is kept) and the hash over them, and a learned fact's fetch time."""
    rec = dict(loop().ask(q))
    for k in ("wall_s", "hash", "ts", "id"):
        rec.pop(k, None)
    rec["graph"] = (rec.get("graph") or {}).get("summary")
    rec["learned"] = [{k: v for k, v in f.items() if k != "fetched_at"} for f in rec.get("learned") or []]
    return rec


@pytest.mark.parametrize("tier", [False, True])
def test_the_loop_answers_from_the_store_on_and_is_as_before_off(monkeypatch, tier):
    if tier:
        monkeypatch.setenv("CB_STATEMENT_TIME", "1")
        monkeypatch.setenv("CB_EVENT_WORDINGS", "1")
    dates, real = {**BIRTH, **DEATH}, DW.restate
    qs = [m[0] for m in MADE + ELIDED + TYPO] + SECOND + CONTROLS
    before = {q: ask(q) for q in qs}
    for q, *_ in MADE + ELIDED + TYPO:
        assert not before[q]["verified"] and before[q]["reason"] == "no_plan" and "restated" not in before[q], q
    monkeypatch.setattr(DW, "restate", lambda q: None)                        # the line as it was
    assert {q: ask(q) for q in qs} == before                                  # off, the edited line is a no-op
    monkeypatch.setattr(DW, "restate", real)
    monkeypatch.setenv("CB_DATE_ASK_WORDINGS", "1")
    for q, rel, subj, *_ in MADE + ELIDED + TYPO:
        rec = ask(q)
        assert rec["verified"] and rec["answer"] == dates[subj], (q, rec.get("reason"), rec.get("answer"))
        assert rec["restated"] == f"What is the {rel} of {subj}?" and rec["plan"] == [rel], q
    for q in SECOND + CONTROLS:                                               # never this table's: as off
        assert ask(q) == before[q], q
