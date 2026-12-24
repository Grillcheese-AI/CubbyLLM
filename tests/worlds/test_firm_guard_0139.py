"""Order 0139, after round 2: the guards, on examples written for them (never round 2's rows). A measure is answered
only by a measure; a fact that repeats the question is not an answer; a newer dated note wins over an older one."""
import pathlib

import pytest

from cubbyllm.worlds.firm import nightly
from cubbyllm.worlds.firm.answer import answer
from cubbyllm.worlds.firm.index import FirmIndex


@pytest.fixture()
def idx(tmp_path):
    root = tmp_path / "Northwind"
    (root / "projects").mkdir(parents=True)
    (root / "equipment").mkdir()
    (root / "meetings").mkdir()
    (root / "projects" / "projects.csv").write_text(
        "Project,Name,Lead,Due date\nN-1,Harbour pier survey,Ada Okafor,2026-05-01\n"
        "N-2,Millbrook culvert inspection,Tom Reyes,2026-06-12\n", encoding="utf-8")
    (root / "equipment" / "booms.csv").write_text(
        "Boom,Site,Length (m)\nB-7,Quarry gate,14\nB-9,North yard,22\n", encoding="utf-8")
    (root / "meetings" / "2026-01-05_team_meeting.md").write_text(
        "# Team meeting, 5 January 2026\n\n- Chair: Ada Okafor\n- Next meeting: 2 February 2026.\n", encoding="utf-8")
    (root / "meetings" / "2026-02-02_team_meeting.md").write_text(
        "# Team meeting, 2 February 2026\n\n- Chair: Tom Reyes\n- Next meeting: 2 March 2026.\n", encoding="utf-8")
    store = tmp_path / "store.sqlite"
    nightly.run(root, store, lambda *_: None)
    i = FirmIndex(store)
    yield i
    i.close()


def test_a_length_question_is_not_answered_with_a_date(idx):
    r = answer(idx, "How long is the Harbour pier survey?")
    assert r["kind"] == "dont_know" and "2026-05-01" not in r["reply"]


def test_a_length_question_is_answered_by_a_length_column(idx):
    r = answer(idx, "How long is boom B-9?")
    assert r["kind"] == "answer" and "22" in r["reply"] and r["at"][0]["cell"] == "C3"


def test_a_date_question_still_takes_the_date_column(idx):
    r = answer(idx, "When is the Millbrook culvert inspection due?")
    assert r["kind"] == "answer" and "2026-06-12" in r["reply"]


def test_the_newer_note_wins_on_the_same_label(idx):
    r = answer(idx, "When is the next team meeting?")
    assert "2 February" not in r["reply"]
    assert r["kind"] == "dont_know" or ("2 March" in r["reply"] and "2026-02-02" in r["at"][0]["file"])


def test_a_fact_that_repeats_the_question_is_not_an_answer(idx):
    r = answer(idx, "When is the next team meeting after the one on 2 February 2026?")
    assert "Next meeting: 2 February" not in r["reply"]
    assert r["kind"] == "dont_know" or "2 March" in r["reply"]


def test_an_older_note_still_answers_what_only_it_says(idx):
    r = answer(idx, "Who chaired the team meeting on 5 January 2026?")
    assert r["kind"] == "answer" and "Ada Okafor" in r["reply"]


def test_c_the_note_a_question_names_by_its_day_answers_with_or_without_the_year(idx):
    r = answer(idx, "Who chaired the team meeting on 2 February?")
    assert r["kind"] == "answer" and "Tom Reyes" in r["reply"] and "2026-02-02" in r["at"][0]["file"]
    old = answer(idx, "Who chaired the team meeting on 5 January?")
    assert old["kind"] == "answer" and "Ada Okafor" in old["reply"] and "2026-01-05" in old["at"][0]["file"]
    fr = answer(idx, "Qui a présidé la réunion d'équipe du 5 janvier 2026 ?", "fr")
    assert "Tom Reyes" not in fr["reply"]


def test_c_another_days_note_never_answers_for_the_day_named(idx):
    r = answer(idx, "Who chaired the team meeting on 9 March?")
    assert r["kind"] == "dont_know" and "Tom Reyes" not in r["reply"] and "Ada Okafor" not in r["reply"]


def test_c_the_days_a_question_names():
    from cubbyllm.worlds.firm.guard import days_named
    assert days_named("the meeting on 12 January") == {"--01-12"}
    assert days_named("the meeting on 12 January 2026") == {"2026-01-12"}
    assert days_named("la réunion du 5 janvier") == {"--01-05"}
    assert days_named("When is the next meeting?") == set()


@pytest.fixture()
def staff(tmp_path):
    """A firm whose staff list has an existing technician (2018) and whose newest note names a new one starting soon."""
    root = tmp_path / "Westmark"
    (root / "hr").mkdir(parents=True)
    (root / "meetings").mkdir()
    (root / "hr" / "staff.csv").write_text(
        "Name,Role,Start date\nLena Ortiz,Field technician,2018-04-23\nOmar Diallo,Surveyor,2021-09-01\n", encoding="utf-8")
    (root / "meetings" / "2026-01-12_staff_meeting.md").write_text(
        "# Staff meeting, 12 January 2026\n\n- Chair: Omar Diallo\n", encoding="utf-8")
    store = tmp_path / "store.sqlite"
    nightly.run(root, store, lambda *_: None)
    i = FirmIndex(store)
    yield i
    i.close()


def test_a_question_looking_ahead_is_not_answered_with_a_past_date(staff):
    r = answer(staff, "When does our new field technician start?")
    assert "2018-04-23" not in r["reply"]


def test_a_plain_question_still_takes_the_cells_date(staff):
    r = answer(staff, "When did Lena Ortiz start?")
    assert r["kind"] == "answer" and "2018-04-23" in r["reply"]


def test_the_time_check_itself():
    from cubbyllm.worlds.firm import guard
    idx = type("I", (), {"db": type("D", (), {"execute": staticmethod(
        lambda *a: [("meetings/2026-01-12_staff_meeting.md",)])})()})()
    assert not guard.time_agrees(idx, "When does the new hire start?", "2018-04-23")
    assert guard.time_agrees(idx, "When does the new hire start?", "2026-02-02")
    assert not guard.time_agrees(idx, "When did the former office lease end?", "2027-01-01")
    assert guard.time_agrees(idx, "What is the start date of Lena Ortiz?", "2018-04-23")


def test_a_cell_whose_header_sets_the_time_is_said_as_the_file_says():
    from cubbyllm.worlds.firm import guard
    idx = type("I", (), {"db": type("D", (), {"execute": staticmethod(
        lambda *a: [("meetings/2026-01-12_staff_meeting.md",)])})()})()
    assert guard.time_agrees(idx, "When is level L-1 next due for calibration?", "2025-11-19", "Next due")   # overdue
    assert not guard.time_agrees(idx, "When is level L-1 next due for calibration?", "2025-11-19", "Last calibrated")
