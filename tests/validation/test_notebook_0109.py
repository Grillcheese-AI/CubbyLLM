"""Order 0109: the notebook builds, every code cell parses, and its shares and starts are the order's."""
import ast
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_the_notebook_builds():
    subprocess.run([sys.executable, str(ROOT / "notebooks" / "_build_more_tokens_0109.py")], check=True, capture_output=True)
    nb = json.loads((ROOT / "notebooks" / "more_tokens_0109.ipynb").read_text(encoding="utf-8"))
    src = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    for s in src:
        ast.parse(re.sub(r"(?m)^(\s*)!.*$", r"\1pass", s))
    text = "\n".join(src)
    assert "base450m_cont_stable_end.pt" in text
    assert '\\"entities\\": 0.3' in text and '\\"math\\": 0.0,' in text and '\\"plans\\": 0.05' in text and '"CB_STEPS": "25025"' in text and "grow_mem" not in text
