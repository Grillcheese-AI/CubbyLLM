"""Order 0146, item 3: the mention spans are made on 0109's own line, character for character, and each span holds
the name of its item."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import entity_lines_0109 as L  # noqa: E402
import qfhrr_spans_0146 as Q  # noqa: E402

LAB = {"Q30": ("United States", "États-Unis", None), "Q142": ("France", "France", None), "Q5": ("human", "humain", None),
       "Q901": ("scientist", "scientifique", None), "Q902": (None, None, "Mul Name"), "Q903": ("scientist", None, None),
       "Q904": ("Line\nBreak", None, None), "Q905": (None, None, None)}
ENTS = [
    {"id": "Q1", "names": [["en", 0, "Ada Lovelace"], ["en", 1, "Ada King"], ["en", 1, "Augusta Ada"],
                           ["en", 2, "English mathematician"], ["fr", 0, "Ada Lovelace"], ["mul", 1, "A. L."]],
     "times": [[569, "+1815-12-10T00:00:00Z", 11, 0], [570, "+1852-11-27T00:00:00Z", 11, 0]],
     "facts": [[31, "Q5"], [106, "Q901"], [106, "Q903"], [106, "Q902"], [27, "Q30"], [27, "Q142"], [27, "Q905"],
               [19, "Q904"]]},
    {"id": "Q2", "names": [["fr", 0, "Seulement en français"], ["fr", 2, "une description"]], "facts": [[17, "Q142"]]},
    {"id": "Q3", "names": [["mul", 0, "Mul Only"]], "facts": []},
    {"id": "Q4", "names": [["de", 0, "Nur Deutsch"]]},
]


def test_the_spans_are_made_on_0109s_own_line_and_hold_their_names(monkeypatch):
    monkeypatch.setattr(L, "LABELS", dict(LAB))
    for ent in ENTS:
        for lang in ("en", "fr"):
            text, sp = Q.spans(ent, lang)
            assert text == L.line(ent, lang)
            for s, e, q, k in sp:
                said = text[s:e]
                if k in (0, 1, 2, 3):
                    assert q == ent["id"]
                else:
                    t = LAB[q]
                    assert said == (t[0 if lang == "en" else 1] or t[2]).replace("\n", " ")
        doc, sp = Q.doc_spans(ent)
        assert doc == L.doc(ent)
    text, sp = Q.spans(ENTS[0], "en")
    kinds = [Q.KINDS[k] for *_, k in sp]
    assert kinds == ["head_en", "alias_en", "alias_en", "alias_en", "fact_en", "fact_en", "fact_en", "fact_en",
                     "fact_en"]
    assert [q for _, _, q, k in sp if k == 4] == ["Q901", "Q902", "Q30", "Q142", "Q904"]   # "scientist" said once


def test_the_french_spans_move_by_the_english_line_and_its_newline(monkeypatch):
    monkeypatch.setattr(L, "LABELS", dict(LAB))
    doc, sp = Q.doc_spans(ENTS[0])
    en = L.line(ENTS[0], "en")
    fr_spans = [(s, e) for s, e, _, k in sp if k % 2 == 1]
    assert fr_spans and all(s > len(en) for s, _ in fr_spans)
    assert all(doc[s:e] == L.line(ENTS[0], "fr")[s - len(en) - 1:e - len(en) - 1] for s, e in fr_spans)
    assert Q.doc_spans(ENTS[3]) == ("", [])


def test_each_mention_carries_its_facts_property_in_0109s_order(monkeypatch):
    monkeypatch.setattr(L, "LABELS", dict(LAB))
    doc, sp, props = Q.doc_spans_props(ENTS[0])
    assert (doc, sp) == Q.doc_spans(ENTS[0]) and len(props) == len(sp)
    en = [p for (_, _, _, k), p in zip(sp, props) if k % 2 == 0]
    occ, cit, born = (Q.PROP_INDEX[p] for p in (106, 27, 19))
    assert en == [Q.NO_PROP] * 4 + [occ, occ, cit, cit, born]       # head and aliases off a fact
    assert all((p == Q.NO_PROP) == (k < 4) for (_, _, _, k), p in zip(sp, props))
    assert Q.doc_spans_props(ENTS[3]) == ("", [], [])
