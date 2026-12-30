"""Order 0175, item 2's counts (`validation/links_0175.py`): a link is counted vouched only when the cache's labels
for the subject item, the property and the object make its own key; the cache is only read."""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import links_0175  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402


def test_a_link_is_vouched_only_by_the_subject_items_own_label(tmp_path):
    c = tmp_path / "wikidata_cache"
    c.mkdir()
    links = {normalize("Ska is the genre of Lumen"): ["Q5"], normalize("Ska is the genre of my name"): ["Q5"]}
    (c / "_links.json").write_text(json.dumps(links), encoding="utf-8")
    claim = {"mainsnak": {"datavalue": {"type": "wikibase-entityid", "value": {"id": "Q5"}}}}
    (c / "a.json").write_text(json.dumps({"entities": {"Q1": {"claims": {"P136": [claim]}}}}), encoding="utf-8")
    labs = {q: {"labels": {"en": {"value": v}}} for q, v in (("Q1", "Lumen"), ("P136", "genre"), ("Q5", "Ska"))}
    (c / "b.json").write_text(json.dumps({"entities": labs}), encoding="utf-8")
    before = {p.name: p.read_bytes() for p in c.iterdir()}
    out = tmp_path / "out.json"
    assert links_0175.main(["--cache", str(c), "--out", str(out), "--workers", "1"]) == 0
    got = json.loads(out.read_text(encoding="utf-8"))
    assert (got["links"], got["vouched"], got["not_vouched"]) == (2, 1, 1)
    assert (got["of_my_name"], got["of_my_name_vouched"]) == (1, 0)
    assert {p.name: p.read_bytes() for p in c.iterdir()} == before                # only read
    assert "my name" not in out.read_text(encoding="utf-8") and "lumen" not in out.read_text(encoding="utf-8").lower()
