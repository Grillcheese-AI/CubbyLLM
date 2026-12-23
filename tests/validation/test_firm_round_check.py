"""Order 0139's set check: a place must hold one of its row's forms as the file writes it, its form is the file's,
and the row's form follows its places."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
from firm_round_check import check  # noqa: E402


def _firm(tmp_path):
    for run in ("firm_run1", "firm_run2"):
        d = tmp_path / run / "office"
        d.mkdir(parents=True)
        (d / "rates.csv").write_text("item,rate\nsurvey,92\n", encoding="utf-8")
        (d / "notes.md").write_text("Owner: Fatima Haddad\nThe office closes at 3 pm on Fridays in the summer.\n",
                                    encoding="utf-8")
    return tmp_path


def test_a_cell_must_hold_a_form_as_the_file_writes_it(tmp_path):
    firm = _firm(tmp_path)
    ok = {"id": "a", "kind": "answer", "answer": ["92"], "form": "cell",
          "at": [{"file": "office/rates.csv", "cell": "B2", "form": "cell"}]}
    dollar = dict(ok, id="b", answer=["$92"])                               # the key's symbol the file lacks
    got = check({"questions": [ok, dollar]}, firm)
    assert got["N"] == 2 and got["problems"] == ["b: cell B2 holds '92', none of the forms"]


def test_the_form_is_the_files_and_the_row_follows_its_places(tmp_path):
    firm = _firm(tmp_path)
    fact = {"id": "c", "kind": "answer", "answer": ["Fatima Haddad"], "form": "passage",
            "at": [{"file": "office/notes.md", "form": "passage"}]}
    got = check({"questions": [fact]}, firm)
    assert got["problems"] == ["c: office/notes.md is fact, the set says passage",
                               "c: the row's form is fact, the set says passage"]


def test_also_lists_other_places_holding_the_answer_for_review(tmp_path):
    firm = _firm(tmp_path)
    (tmp_path / "firm_run2" / "office" / "copy.csv").write_text("item,rate\nsurvey,92\n", encoding="utf-8")
    q = {"id": "a", "kind": "answer", "answer": ["92"], "form": "cell",
         "at": [{"file": "office/rates.csv", "cell": "B2", "form": "cell"}]}
    got = check({"questions": [q]}, firm, also=True)
    assert got["problems"] == [] and got["also_at"] == ["a: also at office/copy.csv B2, not in at"]
