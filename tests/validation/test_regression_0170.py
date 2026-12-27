"""Order 0170's regression causes: the route (the record's why), the guard (a bare reply before, not now), a talk turn
that drew another draft, and anything else."""
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..", "validation")]
import regression_0170 as X  # noqa: E402
from cubbyllm.reasoning import fact_route  # noqa: E402

Q, S = "Could you give me Stoyan Predev's place of birth?", "Stoyan Predev"


def test_the_causes():
    assert X.WHY == fact_route.WHY
    assert X.cause(Q, S, {"route": {"why": X.WHY}}, "Stoyan Predev", None, "chat", "ask") == "the route"
    assert X.cause(Q, S, {}, "Stoyan Predev", "I don't know that one.", "chat", "chat") == "the guard"
    assert X.cause("Hi!", None, {}, "Hello!", "Hey there!", "chat", "chat") == "talk drew another draft"
    assert X.cause("Where was X born?", "X", {}, None, "Paris", "ask", "ask") == "not the rule"
    assert X.cause(Q, S, {}, "I don't know.", "I don't know.", "ask", "ask", {"answer": None, "reason": "emit_error"},
                   {"answer": None, "reason": "no_plan"}) == "a refusal renamed"
