"""Order 0171's item 0: a slot is found in any of its forms and a real sentence has none; an echo is the question
said back (case and punctuation aside), a near echo is counted apart, and a sentence that quotes a word of the
question is neither; a read's talk rows carry their talk position and previous exchange; two reads of one set at one
commit are compared row by row, each difference with its cause."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
X = pytest.importorskip("count_0171")


def test_a_slot_in_each_form_and_none_in_a_sentence():
    assert X.slot("[date],") == "[word]"
    assert X.slot("Il est né le [date de naissance].") == "[word]"
    assert X.slot("Hello {name}!") == "{word}"
    assert X.slot("Born in <PLACE>.") == "<word>"
    assert X.slot("It is $1.") == "$N"
    assert X.slot("Born in %s.") == "%s"
    assert X.slot("Born on ___.") == "___"
    assert X.slot("I'm not sure.") is None
    assert X.slot("Stoyan Predev was born in Sofia.") is None


def test_an_echo_a_near_echo_and_a_sentence_that_quotes_a_word():
    q = "Pourrais-tu me donner le lieu de naissance de Gary Tinterow ?"
    assert X.echo("Pourrais-tu me donner le lieu de naissance de Gary Tinterow ?", q) == "echo"
    assert X.echo("pourrais tu me donner le lieu de naissance de gary tinterow", q) == "echo"
    assert X.echo("Oui. Pourrais-tu me donner le lieu de naissance de Gary Tinterow ? Je cherche.", q) == "echo"
    assert X.echo("Pourrait-tu me donner le lieu de naissance de Gary Tinterow ?", q) == "near"
    assert X.echo("Je ne connais pas le lieu de naissance de Gary Tinterow.", q) is None
    assert X.echo("I have no information about Martin Rodler.",
                  "Could you give me Martin Rodler's place of birth?") is None
    assert X.echo("", q) is None


def _read(folder: pathlib.Path, name: str, rows: list, commit: str = "c0ffee00", sha: str = "5e7") -> str:
    p = folder / f"{name}.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (folder / f"{name}.meta.json").write_text(json.dumps(
        {"commit": commit, "set_sha256": sha, "dirty_files": [], "started": name, "flags": {}}), encoding="utf-8")
    return str(p)


def _talk(rid, text, reply):
    return {"id": rid, "text": text, "rec": {"kind": "chat", "reply": reply}}


def _ask(rid, text):
    return {"id": rid, "text": text, "rec": {"kind": "ask", "answer": None}}


def test_walk_gives_each_talk_row_its_position_and_previous_exchange(tmp_path):
    p = _read(tmp_path, "a", [_talk("r0", "Hi", "Hello."), _ask("r1", "Where?"), _talk("r2", "And you?", "Fine.")])
    rows = X.walk(p)
    assert [r["before"] for r in rows] == [0, 1, 1]
    assert rows[0]["prev"] is None and rows[2]["prev"] == ("Hi", "Hello.")


def test_two_reads_at_one_commit_compared_with_causes(tmp_path, monkeypatch):
    monkeypatch.setattr(X.C, "set_rows", lambda benches: {})
    a = [_talk("r0", "Hi", "Hello."), _talk("r1", "Q1", "One."), _talk("r2", "Q2", "Two.")]
    b = [_ask("r0", "Hi"), _talk("r1", "Q1", "Uno."), _talk("r2", "Q2", "Dos.")]
    _read(tmp_path, "2026-12-27_a", a)
    _read(tmp_path, "2026-12-27_b", b)
    _read(tmp_path, "2026-12-27_c", [_talk("r1", "Q1", "One.")], commit="deadbeef")   # another commit: not paired
    monkeypatch.setattr(X.B.C, "reads", lambda folder, since: sorted(str(p) for p in pathlib.Path(folder).glob("*.jsonl")))
    out = X.count([str(tmp_path)], str(tmp_path), "2026-12-25")
    assert out["talk rows compared (in both reads of a pair)"] == 2
    assert out["talk rows that differ"] == 2
    assert out["differ, by cause"] == {"both": 2}                  # one talk turn fewer before, another exchange
    assert out["talk rows compared, same flags in both reads"] == 2
