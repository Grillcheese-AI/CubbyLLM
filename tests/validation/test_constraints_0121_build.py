"""Order 0121's rows and read: a TinyGSM record becomes one constraint row, solved by 0119's helper and certified by
the real VM, its gold checked (a differing gold is dropped, named); an emitted set is judged alone (answer, or the
cause it is refused); the refusals are counted by cause. Skipped where no VM is configured."""
from __future__ import annotations

import pytest

try:                                                             # importorskip catches only ImportError, and a libz3
    import z3  # noqa: F401                                      # that will not load raises Z3Exception
except Exception as e:                                           # noqa: BLE001
    pytest.skip(f"z3 does not load here: {e}", allow_module_level=True)
pytest.importorskip("sympy")

from validation.builders.constraints_0121 import convert, prompt_of  # noqa: E402
from validation.exp_0121_read import causes, judge, prompt_of as read_prompt, table_of  # noqa: E402

QUESTION = "Mark has 10 crayons. He gives 2 crayons to his sister and loses another 4. How many crayons are left?"
PROGRAM = """program GSM1 implements ISolver {
    @external
    public function solve(input: Input): Output {
        create s0 : quantity;   # step 0: 10 - 2 = 8
        assign s0 = 10;
        sub s0, 2;
        create s1 : quantity;   # step 1: 8 - 4 = 4
        assign s1 = 0;
        add s1, s0;
        sub s1, 4;
        sum s1;
        query s1;
        return s1;
    }
}
"""


def _rec(gold="4"):
    return {"id": "tinygsm-t1", "task": "arithmetic", "subtype": "steps=2", "split": "train", "prompt": QUESTION,
            "program": PROGRAM, "gold": gold}


@pytest.fixture(scope="module")
def tools():
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning.math_helper import MathHelper
    from cubbyllm.reasoning.math_turn import session_vm
    try:
        session = cc.CubelangSession()
    except Exception as e:                                       # noqa: BLE001
        pytest.skip(f"no VM: {e}")
    helper = MathHelper()
    yield helper, session_vm(session)
    helper.close()
    session.close()


def test_a_record_becomes_one_certified_row(tools):
    row, why = convert(_rec(), *tools)
    assert why == "kept" and row["gold"] == "4" and row["unique"] == "defined in order"
    assert row["prompt"].startswith("Question:\n") and row["prompt"].endswith("\nConstraints:\n")
    assert "[N1: 10]" in row["prompt"]
    assert row["program"] == "Unknowns: s0, s1\ns0 = $N1 - $N2\ns1 = s0 - $N3\nFind: s1\n"     # no digit copied


def test_a_gold_the_vm_does_not_reach_is_dropped(tools):
    row, why = convert(_rec(gold="5"), *tools)
    assert row is None and why == "the VM's answer differs from the program's"
    row, why = convert(_rec(gold="3.9999999999999996"), *tools)
    assert row is None and why.endswith("a float's rounding in its gold")


def test_the_read_prompt_is_the_rows(tools):
    row, _ = convert(_rec(), *tools)
    assert read_prompt(table_of(QUESTION)) == row["prompt"]
    assert prompt_of("Question:\nx\nProgram:\n") == "Question:\nx\nConstraints:\n" and prompt_of("x") is None


def test_judge_answers_or_names_the_cause(tools):
    t = table_of(QUESTION)
    assert judge("Unknowns: s0, s1\ns0 = $N1 - $N2\ns1 = s0 - $N3\nFind: s1\n", t, *tools) == ("4", None)
    assert judge("Unknowns: s0\ns0 = $N1 - $N2 - $N3\nFind: s0\n</s>", t, *tools) == ("4", None)
    assert judge("create s0 : quantity;", t, *tools) == (None, "not a constraint set")
    assert judge("Unknowns: s0\ns0 = $N9\nFind: s0\n", t, *tools) == (None, "a slot the host does not have")
    assert judge("Unknowns: s0\ns0 = $N1\ns0 = $N2\nFind: s0\n", t, *tools) == (None, "no solution")
    assert judge("Unknowns: a, b\na * b = $N1 - $N2\na = b + $N2\nFind: a\n", t, *tools)[1] == "not shown unique"
    assert judge("Unknowns: a, b\na * b = $N1\na = b + $N2\nFind: a\n", t, *tools)[1] == "Z3: an irrational solution"


def test_causes_at_k_and_m():
    rows = [{"tries": [{"answer": "4", "refused": None}] * 8},                                   # spoken
            {"tries": [{"answer": "4", "refused": None}] * 4 + [{"answer": "5", "refused": None}] * 4},
            {"tries": [{"answer": None, "refused": "no solution"}] * 8}]
    assert causes(rows, 8, 7) == {"the votes split (or too few certified)": 1, "every try refused: no solution": 1}


UNIT_Q = "Sam swims for 2 hours. How many minutes does he swim?"
UNIT_PROGRAM = """    public function solve(input: Input): Output {
        create s0 : quantity;   # step 0: 2 * 60 = 120
        assign s0 = 2;
        mul s0, 60;
        sum s0;
        query s0;
        return s0;
    }
"""


def test_a_unit_fact_is_the_hosts_slot_in_the_row_and_the_read(tools):
    row, why = convert({**_rec("120"), "prompt": UNIT_Q, "program": UNIT_PROGRAM}, *tools)
    assert why == "kept" and row["program"] == "Unknowns: s0\ns0 = $N1 * $K1\nFind: s0\n"     # 60 is the host's
    assert "[K1 = 60 minutes per hour]" in row["prompt"] and read_prompt(table_of(UNIT_Q)) == row["prompt"]
    assert judge(row["program"], table_of(UNIT_Q), *tools) == ("120", None)
