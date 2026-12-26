"""validation/replay_0163.py on made rows: a census row of the form "os" replayed through the check, one of the form
"so" counted and not replayed, and a read's turns matched to its rows by question."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import replay_0163 as RP  # noqa: E402

from cubbyllm.reasoning import place_relation, worlds_agree  # noqa: E402
from cubbyllm.worlds.base import FactStore  # noqa: E402

TABLE = {"properties": {"P19": {"label": {"en": "place of birth"}, "aliases": {"en": ["birthplace"]}},
                        "P569": {"label": {"en": "date of birth"}, "aliases": {"en": ["birth date"]}}}}
ONE = [{"pid": 2302, "rank": 1, "value": {"entity": "Q52060874"}}]


class Store:
    E = {"P19": {"statements": ONE}, "P569": {"statements": ONE},
         "Q1": {"names": [["en", 0, "Clark Wissler"]], "statements": [{"pid": 19, "rank": 1, "value": {"entity": "Q10"}}]},
         "Q10": {"names": [["en", 0, "Hagerstown"]], "statements": [{"pid": 17, "rank": 1, "value": {"entity": "Q99"}}]},
         "Q20": {"names": [["en", 0, "Cambridge City"]], "statements": [{"pid": 17, "rank": 1, "value": {"entity": "Q99"}}]},
         "Q99": {"names": [["en", 0, "United States"]], "statements": []}}

    def entity(self, q):
        return self.E.get(q, {})

    def items(self, text):
        return {q for q, e in self.E.items() if q[0] == "Q" and any(n.lower() == text.lower() for _l, _r, n in e.get("names", []))}


@pytest.fixture
def armed(monkeypatch):
    monkeypatch.setenv(worlds_agree.FLAG, "1")
    monkeypatch.setattr(place_relation, "_TABLE", place_relation.load(TABLE))
    monkeypatch.setattr(worlds_agree, "STORE", Store())
    monkeypatch.setattr(worlds_agree, "_SINGLE", {})


WISSLER = "Cambridge City is the birthplace of Clark Wissler"


def test_the_census_replays_the_os_form_and_counts_the_so_form(armed):
    ww = FactStore([WISSLER], name="wiki")
    rows = [{"pid": "P19", "subject": "Clark Wissler", "relations": ["BORN_IN"], "wiki": ["Cambridge City"]},
            {"pid": "P276", "subject": "Star Chamber", "relations": ["LOCATION_OF"], "wiki": ["England"]}]
    out = RP.census(rows, ww, None)
    assert out["by property"] == {"P19": {"worlds_disagree": 1}, "P276": {"the form so: not replayed": 1}}
    assert [s["value"] for s in out["rows"][0]["shown"]] == ["Cambridge City", "Hagerstown"]


def test_a_read_is_matched_by_question_and_checked_as_walked(armed, tmp_path):
    ww = FactStore([WISSLER], name="wiki")
    read = [{"id": "birthplace_of_006", "text": "What is the birthplace of Clark Wissler?"},
            {"id": "chat_001", "text": "Tell me about Clark Wissler."}]
    hist = [{"question": read[0]["text"], "verified": True, "answer": "Cambridge City", "trace": [WISSLER]}]
    score = {"rows": {"birthplace_of_006": {"outcome": "wrong"}, "chat_001": {"outcome": "refused"}}}
    paths = []
    for name, data in (("r", read), ("h", hist)):
        p = tmp_path / f"{name}.jsonl"
        p.write_text("".join(json.dumps(x) + "\n" for x in data), encoding="utf-8")
        paths.append(str(p))
    (tmp_path / "s.json").write_text(json.dumps(score), encoding="utf-8")
    out = RP.arm("served", *paths, str(tmp_path / "s.json"), ww, lambda s: None)
    assert out["by class"] == {"birthplace_of": {"wrong | worlds_disagree": 1},
                               "chat": {"refused | no ask-loop turn (the talk route)": 1}}
    assert out["refused by the check"][0]["outcome 0162"] == "wrong"
