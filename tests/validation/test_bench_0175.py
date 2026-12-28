"""Order 0175's acceptance wrapper (`validation/bench_0175.py`) and the manifest tool (`cache_manifest_0175.py`): the
read takes an earlier read's flags and this order's three on top (or none, ``--cache-off``); the manifest is made once,
lists every cache file, and copies the files rewritten in place."""
from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import cache_manifest_0175 as M  # noqa: E402


def test_the_reads_flags_are_the_earlier_reads_and_this_orders_three(tmp_path, monkeypatch):
    pytest.importorskip("bench_0171")
    import bench_0175 as B

    def earlier(*a, **kw):
        os.environ["CB_EARLIER"] = "1"
        return {"CB_EARLIER": "1"}

    monkeypatch.setenv("CB_CACHE_KEYED", "0")
    on = B.with_cache(earlier, str(tmp_path / "m.json"), str(tmp_path / "_r.scratch"))()
    assert on["CB_EARLIER"] == "1" and on["CB_CACHE_KEYED"] == "1"
    assert on["CB_CACHE_PIN"].endswith("m.json") and on["CB_CACHE_SCRATCH"].endswith("_r.scratch")
    off = B.with_cache(earlier, None, str(tmp_path / "_r.scratch"))()
    assert off == {"CB_EARLIER": "1"} and not any(k in os.environ for k in B.FLAGS)
    for k in ("CB_EARLIER", *B.FLAGS):
        monkeypatch.delenv(k, raising=False)


def test_the_manifest_lists_every_cache_file_copies_the_rewritten_ones_and_is_made_once(tmp_path, capsys):
    data = tmp_path / "data"
    for folder, name in (("wikidata_cache", "a.json"), ("wikidata_cache", "_links.json"), ("web_cache", "search_b.json")):
        (data / folder).mkdir(parents=True, exist_ok=True)
        (data / folder / name).write_text("{}", encoding="utf-8")
    before = {p: p.read_bytes() for p in data.rglob("*") if p.is_file()}
    out = tmp_path / "pins" / "m.json"
    assert M.main(["--data", str(data), "--out", str(out)]) == 0
    m = json.loads(out.read_text(encoding="utf-8"))
    assert sorted(m["files"]) == ["web_cache/search_b.json", "wikidata_cache/_links.json", "wikidata_cache/a.json"]
    assert sorted(m["copied"]) == ["web_cache/search_b.json", "wikidata_cache/_links.json"]
    assert (out.with_suffix(".files") / "wikidata_cache" / "_links.json").is_file()
    assert {p: p.read_bytes() for p in data.rglob("*") if p.is_file()} == before       # the caches: only read
    with pytest.raises(SystemExit, match="made once"):
        M.main(["--data", str(data), "--out", str(out)])


def test_an_invented_name_anywhere_is_a_kill_and_a_real_word_only_where_an_asker_would_sit(tmp_path):
    import words_0175 as W

    scratch, data = tmp_path / "scratch", tmp_path / "data"
    (scratch / "wikidata_cache_keyed").mkdir(parents=True)
    (data / "wikidata_cache").mkdir(parents=True)
    f = scratch / "wikidata_cache_keyed" / "a.json"
    f.write_text(json.dumps({"search": [{"id": "Q9", "label": "Hopeless (song)"}]}), encoding="utf-8")
    out = tmp_path / "w.json"
    W.main(["--scratch", str(scratch), "--data", str(data), "--since", "2020-01-01 00:00:00", "--out", str(out)])
    got = json.loads(out.read_text(encoding="utf-8"))
    assert got["words_found"]["hopeless"]["fields"] == ["label"] and not got["kill"]      # the world's own label
    f.write_text(json.dumps({"q": "about Brindlemoor"}), encoding="utf-8")
    W.main(["--scratch", str(scratch), "--data", str(data), "--since", "2020-01-01 00:00:00", "--out", str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["kill_words"] == ["brindlemoor"]


def test_a_differing_row_is_the_network_only_when_both_reads_fetched_one_request_and_got_other_bodies(tmp_path):
    import pair_0175 as P

    def read(name, rows):
        p = tmp_path / name
        p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return str(p)

    rec = lambda a: {"answer": a, "kind": "ask", "reply": a}                              # noqa: E731
    a = read("a.jsonl", [{"id": "1", "text": "q1", "rec": rec("x"), "pin_fetched": [["r1", "h1"]]},
                         {"id": "2", "text": "q2", "rec": rec("y"), "pin_fetched": []},
                         {"id": "3", "text": "q3", "rec": rec("z")}])
    b = read("b.jsonl", [{"id": "1", "text": "q1", "rec": rec("X"), "pin_fetched": [["r1", "h2"]]},
                         {"id": "2", "text": "q2", "rec": rec("Y"), "pin_fetched": []},
                         {"id": "3", "text": "q3", "rec": rec("z")}])
    got = P.pair(a, b)
    assert (got["rows"], got["the same"], got["differ"]) == (3, 1, 2)
    assert [n["id"] for n in got["network"]] == ["1"] and got["network"][0]["fetches"] == [{"request": "r1", "a": "h1", "b": "h2"}]
    assert [k["id"] for k in got["kill rows"]] == ["2"] and got["kill"]
