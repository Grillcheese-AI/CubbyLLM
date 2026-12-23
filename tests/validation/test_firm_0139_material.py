"""Order 0139's test firm and its questions, pinned before any build: the key sits where it says, the builder
reproduces the committed folders byte for byte, and run 2 differs from run 1 by one changed, one removed and one
added file."""
from __future__ import annotations

import collections
import copy
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation" / "builders")]

import build_firm_0139 as B  # noqa: E402
import check_firm_0139 as C  # noqa: E402


def _hashes(root: pathlib.Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_the_answer_key_sits_where_it_says():
    qs = C.load()
    assert C.problems(qs) == []
    langs = collections.Counter(q["lang"] for q in qs)
    assert len(qs) == 200 and langs["fr"] >= 40


def test_the_check_catches_a_wrong_key():
    qs = copy.deepcopy(C.load())
    a = next(q for q in qs if q["id"] == "A001")
    a["answer"] = ["every three hours"]
    c = next(q for q in qs if q["id"] == "C002")
    c["run2"]["answer"] = ["In progress"]                     # run 2's register says Completed
    bad = C.problems(qs)
    assert any(b.startswith("A001 run1") for b in bad) and any(b.startswith("C002") for b in bad)


def test_the_builder_reproduces_the_committed_firm(tmp_path):
    assert B.build(tmp_path) == (59, 59)
    for run in ("firm_run1", "firm_run2"):
        assert _hashes(tmp_path / run) == _hashes(B.HERE / run)


def test_run_two_changes_one_file_removes_one_and_adds_one():
    h1, h2 = _hashes(B.HERE / "firm_run1"), _hashes(B.HERE / "firm_run2")
    assert [k for k in h1 if k in h2 and h1[k] != h2[k]] == ["projects/project_register.xlsx"]
    assert [k for k in h1 if k not in h2] == ["meetings/2025-02-10_partners_meeting.md"]
    assert [k for k in h2 if k not in h1] == ["meetings/2026-01-12_staff_meeting.md"]


def test_the_firm_has_the_five_types_and_the_two_files_to_skip():
    kinds = collections.Counter(p.suffix for p in (B.HERE / "firm_run1").rglob("*") if p.is_file())
    assert {".pdf", ".docx", ".txt", ".md", ".xlsx", ".csv"} <= set(kinds) and sum(kinds.values()) == 59
    scan = (B.HERE / "firm_run1" / "scans" / "2024_northgate_master_agreement_scan.pdf").read_bytes()
    locked = (B.HERE / "firm_run1" / "hr" / "salary_bands_2025.pdf").read_bytes()
    assert b"/Image" in scan and b"/Font" not in scan        # an image, no text layer
    assert b"/Encrypt" in locked
