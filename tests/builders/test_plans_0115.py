"""Order 0115: a plan's documents are its step rows as the seat reads them, every step's value the VM's."""
from __future__ import annotations

from collections import Counter

from validation.builders import plans_0115 as P
from validation.sft.import_tinygsm import to_record

Q = "Mark has 10 crayons. He gives 2 crayons to his sister and loses another 4. How many crayons does Mark have left?"
CODE = "def simple_math_problem() -> int:\n    a = 10 - 2\n    b = a - 4\n    result = b\n    return result\n"


class FakeVM:
    """Answers each step with the next value given, and keeps the programs it was sent."""

    def __init__(self, values):
        self.values, self.programs = list(values), []

    def run(self, src, fn="solve"):
        self.programs.append(src)
        return {"ok": True, "result": self.values.pop(0)}


def _rows(values):
    n, bad = Counter(), []
    vm = FakeVM(values)
    return P.plan_rows(to_record(Q, CODE, 1), vm, n, bad), vm, n, bad


def test_the_documents_are_the_step_rows_as_the_seat_reads_them():
    rows, vm, n, _ = _rows(["8", "4"])
    assert [r["subtype"].split(";")[0] for r in rows] == ["step 0/2", "step 1/2", "stop 2/2"]
    docs = [P.text(r) for r in rows]
    assert docs[0].startswith("Question:\nMark has [N1: 10] crayons") and "\nProgram:\n" in docs[0]
    assert "So far:\n[S1: 8 = N1 - N2]\nProgram:\n" in docs[1] and "$S1" in docs[1].split("Program:\n")[1]
    assert docs[2].rstrip().endswith("return $S2;")
    assert n["vm_runs"] == 2 and len(vm.programs) == 2          # the stop is not run: recut checked it against the gold


def test_the_vm_runs_the_filled_block_as_the_loop_wraps_it():
    _, vm, _, _ = _rows(["8", "4"])
    assert "assign s0 = 10;" in vm.programs[0] and "sub s0, 2;" in vm.programs[0] and "$" not in vm.programs[0].split("solve")[1]
    assert "assign s1 = 8;" in vm.programs[1] and "return s1;" in vm.programs[1]


def test_a_plan_the_vm_does_not_agree_with_is_dropped_whole():
    rows, _, n, bad = _rows(["8", "4.0000000012"])
    assert rows is None and n["vm_disagrees"] == 1 and n["vm_disagrees: another value"] == 1
    assert bad[0]["row"] == "4" and bad[0]["vm"] == "4.0000000012"
    rows, _, n, _ = _rows([None, "4"])
    assert rows is None and n["vm_disagrees: did not run"] == 1


def test_every_document_of_a_plan_carries_the_plan_id_so_the_tail_holds_whole_plans(tmp_path, monkeypatch):
    rec = to_record(Q, CODE, 7)
    src = tmp_path / "s.jsonl"
    src.write_text(__import__("json").dumps(rec) + "\n", encoding="utf-8")
    n = Counter()
    got = list(P.docs([str(src)], FakeVM(["8", "4"]), set(), n, []))
    assert {k for k, _ in got} == {rec["id"]} and len(got) == 3 and n["plans"] == 1
    assert list(P.docs([str(src)], FakeVM(["8", "4"]), P_ban(), Counter(), [])) == []


def P_ban():
    from validation.sft.import_tinygsm import shingles
    return shingles(Q)
