"""Order 0175, item 0: the cache inventory sorts each file by its body and shows no asked text outside the window it
is given; the rows table groups the replies by the talk flags and the time of the write."""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "validation" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cache(tmp: pathlib.Path) -> pathlib.Path:
    c = tmp / "wikidata_cache"
    c.mkdir()
    files = {
        "a.json": {"searchinfo": {"search": "a phrase someone typed"}, "search": [{"id": "Q1"}]},
        "b.json": {"searchinfo": {"search": "born"}, "search": [{"id": "P569"}, {"id": "P19"}]},
        "c.json": {"entities": {"Q1": {"claims": {"P31": []}}}},
        "d.json": {"entities": {"P31": {"labels": {"en": {"value": "instance of"}}}}},
        "e.json": {"entities": {"Q999": {"id": "Q999", "missing": ""}}},
        "_links.json": {"x is the genre of y": ["Q2"], "z is the father of w": ["Q3", "Q4"]},
        "_choices.json": {"y|Q2,Q5": {"anon": {"item": "Q2", "t": 1}, "u1": {"item": "Q5", "t": 2}}},
    }
    for n, body in files.items():
        (c / n).write_text(json.dumps(body), encoding="utf-8")
    (c / "f.json.torn").write_text("{", encoding="utf-8")
    old = time.time() - 3600
    for n in ("b.json", "c.json", "d.json", "e.json"):
        os.utime(c / n, (old, old))
    return c


def test_kinds_counts_and_tables(tmp_path):
    inv = _load("cache_inventory_0175")
    c = _cache(tmp_path)
    got = inv.scan(c, None)
    assert got["files"] == 8 and got["unreadable"] == 0
    assert dict(got["by_kind"]) == {"search_item": 1, "search_property": 1, "claims": 1, "labels": 1, "missing": 1,
                                    "aside.torn": 1, "_links.json": 1, "_choices.json": 1}
    assert dict(got["keep_asked_text"]) == {"search_item": 1, "search_property": 1}
    assert got["window"] == []
    t = inv.tables(c)
    assert {k: t["_links.json"][k] for k in ("facts", "items", "facts_with_two_items")} == \
        {"facts": 2, "items": 3, "facts_with_two_items": 1}
    assert {k: t["_choices.json"][k] for k in ("ambiguities", "votes", "askers")} == \
        {"ambiguities": 1, "votes": 2, "askers": 2}


def test_asked_text_only_inside_the_window(tmp_path):
    inv = _load("cache_inventory_0175")
    c = _cache(tmp_path)
    now = time.time()
    got = inv.scan(c, (now - 600, now + 600))          # the last ten minutes: a.json and the tables, not b.json
    shown = json.dumps(got, default=dict)
    assert "a phrase someone typed" in shown and '"born"' not in shown
    assert [r["file"] for r in got["window"] if r.get("asked")] == ["a.json"]


def _read(d: pathlib.Path, name: str, started: str, env: dict, replies: tuple, route: str = "talk") -> pathlib.Path:
    p = d / f"{name}.jsonl"
    rows = [{"id": "unseen_02_005", "text": "Q one?", "t_s": 1.0, "rec": {"kind": "chat", "reply": replies[0],
                                                                       "route": {"cortex": route}}},
            {"id": "unseen_03_002", "text": "Q two?", "t_s": 1.0, "rec": {"kind": "chat", "reply": replies[1]}}]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (d / f"{name}.meta.json").write_text(json.dumps({"started": started, "commit": "abc", "env": env}), encoding="utf-8")
    return p


def test_rows_grouped_by_flags_and_write(tmp_path):
    rows = _load("rows_0175")
    on = {"CB_TALK_SEED": "1", "CB_TALK_WHOLE": "1"}
    a = _read(tmp_path, "a", "2026-12-27 19:57:28", on, ("old", "Sure!"))
    b = _read(tmp_path, "b", "2026-12-27 15:00:10", {}, ("name", "name2"))
    c = _read(tmp_path, "c", "2026-12-27 21:56:33", {}, ("name", "name2"))
    d = _read(tmp_path, "d", "2026-12-27 22:00:00", {}, ("x", "y"), route="reasoning")    # not talk: listed, not grouped
    out = tmp_path / "out.json"
    assert rows.main(["--out", str(out), "--like", str(a), str(a), str(b), str(c), str(d), str(c)]) == 0
    got = json.loads(out.read_text(encoding="utf-8"))
    assert [r["read"] for r in got["reads"]] == ["b.jsonl", "a.jsonl", "c.jsonl", "d.jsonl"]
    assert got["replies_by_condition"] == {"flags off, after the write": [["name", "name2"]],
                                           "flags off, before the write": [["name", "name2"]],
                                           "flags on, before the write": [["old", "Sure!"]]}
