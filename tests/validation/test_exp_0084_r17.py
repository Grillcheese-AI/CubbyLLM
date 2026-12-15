"""Order 0084's held-split bench: each arm starts from the same first plan and walk; the retry arms try only after a
refusal they may retry; the read counts right, wrong, new wrong and the tries, and draws the pre-registered lines."""
from __future__ import annotations

import pathlib
import sys
from types import SimpleNamespace as NS

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import exp_0084_r17 as B  # noqa: E402


def program(seed, rels):
    lines = [f'    bind frame, SEED, "{seed}";'] + [f'    bind frame, HOP{i + 1}, "{r}";' for i, r in enumerate(rels)]
    return "function plan(): str {\n" + "\n".join(lines) + "\n    return recover(frame, SEED);\n}\n"


def lr(answer=None, reason=None):
    return NS(result=NS(verified=answer is not None, answer=answer, reason=reason, trace=[NS(fact=f"{answer} is it")] if answer else []))


def match(x, g):
    return "correct" if x == g else "WRONG"


def bench(first_plan, first_reason, walks, tries):
    """`walks`: plan's first relation -> its answer (None: refused retrieval_exhausted); `tries`: arm -> raws."""
    disposed = []

    def dispose(rels, seed):
        disposed.append(rels[0])
        if rels == first_plan:
            return (True, None, lr("paris")) if first_reason == "answered" else (False, first_reason, lr(reason=first_reason))
        ans = walks.get(rels[0])
        return ans is not None, None if ans else "retrieval_exhausted", lr(ans, None if ans else "retrieval_exhausted")
    row = B.one("q?", "paris", lambda q: {"plan": first_plan, "seed": "jean"}, lambda arm, r, why: tries[arm], dispose, match)
    return row, disposed


def test_every_arm_shares_the_first_walk_and_the_retry_arms_try_after_a_refusal():
    row, disposed = bench(["capital"], "plan_does_not_cover_question", {"x": "paris", "y": "rome"},
                          {"sample": [program("jean", ["capital"]), program("jean", ["x"])], "feedback": [program("jean", ["y"])]})
    off, sa, fb = (row["arms"][a] for a in B.ARMS)
    assert disposed == ["capital", "x", "y"]                    # the first walked once; the repeat never
    assert off["final"] == "plan_does_not_cover_question" and off["try"] is None
    assert sa["final"] == "correct" and sa["try"] == 2 and [t["reason"] for t in sa["tries"]] == ["repeat", None]
    assert fb["final"] == "WRONG" and fb["answer"] == "rome" and fb["try"] == 1
    assert sa["s"] >= off["s"] and fb["s"] >= off["s"]


def test_a_clarify_refusal_and_an_answer_are_not_retried():
    tries = {"sample": [program("jean", ["x"])], "feedback": [program("jean", ["x"])]}
    for reason in ("ambiguous_relation", "ambiguous_hop", "answered"):
        row, disposed = bench(["capital"], reason, {"x": "rome"}, tries)
        assert disposed == ["capital"] and {row["arms"][a]["try"] for a in B.ARMS} == {0 if reason == "answered" else None}
        assert len({str(row["arms"][a]) .replace(a, "") for a in B.ARMS}) == 1      # the same record in every arm


def test_no_first_plan_is_refused_in_every_arm_without_a_walk():
    row = B.one("q?", "paris", lambda q: {"plan": None, "refused": "copied_name"}, None, None, match)
    assert {row["arms"][a]["final"] for a in B.ARMS} == {"copied_name"}


def test_the_read_counts_and_draws_the_lines():
    def r(off, sa, fb, s=(1.0, 1.2, 1.1)):
        arm = lambda f, t, sec: {"planned": True, "verified": f in ("correct", "WRONG"), "final": f, "try": t, "s": sec,  # noqa: E731
                                 "answer": {"correct": "a", "WRONG": "b"}.get(f)}
        return {"q": "q", "gold": "a", "arms": {"off": arm(off, 0 if off == "correct" else None, s[0]),
                                                "sample": arm(sa, 2 if sa != off else 0, s[1]), "feedback": arm(fb, 1 if fb != off else 0, s[2])}}
    rows = [r("correct", "correct", "correct")] * 10 + [r("retrieval_exhausted", "correct", "retrieval_exhausted")] * 30
    got = B.read(rows)
    assert got["sample"]["right_gain"] == 30 and got["sample"]["gate"] == {"no_new_wrong": True, "right_gain_30": True, "time_1_5x": True}
    assert got["sample"]["by_try"] == {"0": 10, "2": 30} and got["feedback"]["right_gain"] == 0
    assert got["met"] and not got["kill"] and len(got["sample"]["changed"]) == 30
    bad = B.read(rows + [r("retrieval_exhausted", "retrieval_exhausted", "WRONG")])
    assert bad["kill"] and not bad["met"] and bad["feedback"]["new_wrong"] == ["q"]
    weak = B.read([r("correct", "correct", "correct")] * 10 + [r("retrieval_exhausted", "correct", "retrieval_exhausted")] * 11)
    assert weak["kill"]                                          # +11 < +12 on both arms
