"""Order 0105, step 2: the counter's measures on planted drafts, the drafter's cut as served, the decision line, and
the notebook's builder writes a notebook that parses."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (ROOT, os.path.join(ROOT, "validation")):
    if p not in sys.path:
        sys.path.insert(0, p)

from validation import range_0105 as R  # noqa: E402
from validation import range_draft_0105 as D  # noqa: E402


def _turn(i, drafts, seems=None):
    return {"id": f"d{i}:1", "seems": seems, "drafts": drafts}


def test_finished_drafts_only_and_the_unfinished_counted_apart():
    m = R.measure([_turn(1, ["Hi there. Nice day.", "no end mark here", None, "Yes!"])])
    assert (m["finished"], m["unfinished"], m["drafts"]) == (2, 2, 4)


def test_the_openings_share_and_the_count_per_100():
    same = ["I love that idea. Tell me more."] * 12
    other = [f"Word{i} is here today. Fine." for i in range(8)]
    m = R.measure([_turn(1, same + other)])
    assert m["finished"] == 20 and m["openings_per_100"] == 45.0          # 9 openings in 20
    assert m["top10_opening_share"] == 1.0                                # every opening is in the top ten
    many = [f"Opening{i} goes here. Done." for i in range(20)]
    assert R.measure([_turn(2, many)])["top10_opening_share"] == 0.5


def test_the_likeness_of_a_turns_drafts():
    same = R.measure([_turn(1, ["The cat sat on the mat."] * 4)])
    apart = R.measure([_turn(1, ["The cat sat on the mat.", "Dogs run in the park daily.",
                                 "Rain falls on green hills.", "We sing old songs loudly."])])
    assert same["likeness"] == 1.0 and apart["likeness"] == 0.0 and same["likeness_turns"] == 1
    assert R.measure([_turn(1, ["Only one finished.", "no"])])["likeness"] is None


def test_the_habits():
    m = R.measure([_turn(1, ["How are you?", "I don't have a dog.", "Je n'ai pas de chat.", "What's on your mind? 🙂",
                             "Fine, thanks."])])
    assert m["habits"] == {"ends_on_a_question": 0.4, "i_dont_have": 0.4, "whats_on_your_mind": 0.2}


def test_the_label_word_on_the_rows_shape():
    m = R.measure([_turn(1, ["You seem curious today.", "Nice weather."], seems="curious"),
                   _turn(2, ["That sounds hard.", "I hear you."], seems=None)])
    assert m["label_word"] == 0.5 and m["label_drafts"] == 2


def test_the_decision_line():
    base, a = {"openings_per_100": 60.0}, {"openings_per_100": 40.0}
    assert R.decide({("base", "rows"): base, ("talk_curve_A", "rows"): a})["narrows"] is True
    assert R.decide({("base", "rows"): {"openings_per_100": 59.9}, ("talk_curve_A", "rows"): a})["narrows"] is False
    assert R.decide({("base", "today"): base})["narrows"] is None


def test_the_drafters_cut_is_the_served_one():
    d = D.finish("Hello there. How are you doing tod", True, "hi", "rows")
    assert d["cut"] == "Hello there."                                      # capped: cut back to the last sentence
    assert D.finish("no sentence at all here", True, "hi", "rows")["cut"] is None
    assert D.finish("Fine, thanks.\nCubby: more", False, "hi", "rows")["cut"] == "Fine, thanks."
    assert D.seed_for("d01:1") == D.seed_for("d01:1") != D.seed_for("d01:2")


def test_the_drafters_flags_do_not_leak(monkeypatch):
    for k in D.env_for("rows"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("CB_TALK_FORMAT", "7")
    D.finish("Fine, thanks.", False, "hi", "rows")
    assert os.environ["CB_TALK_FORMAT"] == "7" and "CB_TALK_LINES" not in os.environ


def test_a_drafts_file_and_a_pool_read_back(tmp_path):
    f = tmp_path / "base_rows.jsonl"
    f.write_text(json.dumps({"version": "base", "shape": "rows", "id": "d1:1", "seems": "calm",
                             "drafts": [{"k": 0, "cut": "Calm down."}, {"k": 1, "cut": None}]}) + "\n", encoding="utf-8")
    v, s, turns = R.read_drafts(f)
    assert (v, s) == ("base", "rows") and turns[0]["drafts"] == ["Calm down.", None] and turns[0]["seems"] == "calm"
    p = tmp_path / "pool.jsonl"
    p.write_text(json.dumps({"id": "d1", "turns": [{"drafts": [{"text": "Hi.", "why": None}]}]}) + "\n",
                 encoding="utf-8")
    assert R.read_pool(p) == [{"id": "d1:1", "seems": None, "drafts": ["Hi."]}]


def test_the_notebook_builder_writes_a_notebook_that_parses():
    subprocess.run([sys.executable, os.path.join(ROOT, "notebooks", "_build_range_0105.py")], check=True,
                   capture_output=True)
    nb = json.load(open(os.path.join(ROOT, "notebooks", "range_0105.ipynb"), encoding="utf-8"))
    src = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert "range_draft_0105.py" in src and nb["nbformat"] == 4
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            lines = [(l[:len(l) - len(l.lstrip())] + "pass") if l.lstrip().startswith("!") else l
                     for l in "".join(c["source"]).split("\n")]               # a shell line: Colab's, not Python
            compile("\n".join(lines), "cell", "exec")


def test_code_as_context_rows_are_read_as_they_are():
    rows = {"id": "d01", "n": 2, "lang": "en", "shape": "rows", "diverged": False,
            "text": "Mood: joy 0\nShade: none\nThey seem: curiosity\nUser: hi\nCubby: hello\nUser: and you?\nCubby:"}
    t = D.turn_of(rows)
    assert (t["id"], t["user"], t["seems"], t["prompt"]) == ("d01:2", "and you?", "curiosity", rows["text"])
    today = {"id": "d01", "n": 1, "shape": "today", "text": "Question: what now?\nAnswer:"}
    assert D.turn_of(today)["user"] == "what now?" and D.turn_of(today)["seems"] is None
    mine = {"id": "x:1", "shape": "rows", "prompt": "p", "user": "u", "seems": None}
    assert D.turn_of(mine) is mine


def test_the_drafter_loads_a_real_base_through_load_base(tmp_path):
    """Colab, 2026-12-05: ``load`` called ``model.eval()``, which a CubbyModel does not have. A real tiny checkpoint,
    written as train_base writes one, loads through ``load`` and gives the checkpoint's tensors back."""
    import torch
    sys.path.insert(0, os.path.join(ROOT, "validation"))
    import train_base as tb
    meta = {"kind": "cubby_base", "D": 16, "L": 4, "heads": 2, "window": 4, "attn_every": 3, "ctx": 6, "slots": 3,
            "gen_basis": 3, "gen_rank": 2, "vocab": 128, "vocab_real": 40, "mem_every": 0, "tied": False,
            "causal_ctx": True}
    m = tb.build_model(meta, torch.device("cpu"), 0)
    ck = tmp_path / "tiny.pt"
    torch.save(tb.payload(m, None, 3, meta, {}, {}), ck)
    got = D.load(str(ck), "none", "cpu")
    assert type(got).__name__ == "CubbyModel"
    assert all(torch.equal(p, q) for p, q in zip(tb.params_of(got), tb.params_of(m)))
