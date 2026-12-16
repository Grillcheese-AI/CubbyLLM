"""Order 0134, step 4, item 11 widened (Nick, 2026-12-16): the window of mentions files never reaches 2026; each B
happening's sites are one mention a site, its most confident, the export row's URL among them; pages are fetched in
that order until 2 load, a page already fetched is never fetched again; the count reads each page's own site."""
from __future__ import annotations

import json
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import cascades_coverage_0134 as cov  # noqa: E402


def _write(path: pathlib.Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_the_window_is_every_15_minutes_from_the_report_and_never_reaches_2026():
    w = cov.window("20201231230000", 24)
    assert w[0] == "20201231230000" and w[1] == "20201231231500" and len(w) == 96
    assert cov.window("20251231231500", 24) == ["20251231231500", "20251231233000", "20251231234500"]


def _folder(tmp_path: pathlib.Path) -> pathlib.Path:
    _write(tmp_path / "pages_pick_all.jsonl", [
        {"link": "L1", "episode": 0, "b": "h1", "b_day": "2020-01-02", "gid": 1, "site": "export.com"},
        {"link": "L2", "episode": 3, "b": "h1", "b_day": "2020-01-02", "gid": 1, "site": "export.com"},
    ])
    _write(tmp_path / "coverage_mentions.jsonl", [
        {"gid": 1, "url": "https://a.com/1", "site": "a.com", "conf": 20, "raw": 1, "time": "20200102000000"},
        {"gid": 1, "url": "https://a.com/2", "site": "a.com", "conf": 90, "raw": 1, "time": "20200102010000"},
        {"gid": 1, "url": "https://b.com/1", "site": "b.com", "conf": 50, "raw": 0, "time": "20200102000000"},
        {"gid": 1, "url": "https://c.com/1", "site": "c.com", "conf": 10, "raw": 0, "time": "20200102000000"},
    ])
    _write(tmp_path / "pages_read.jsonl", [{"gid": 1, "url": "https://export.com/x", "site": "export.com",
                                           "b_day": "2020-01-02", "page": "gone", "reason": "404"}])
    return tmp_path


def test_each_site_once_at_its_most_confident_mention_and_the_export_url_among_them(tmp_path):
    folder = _folder(tmp_path)
    cov.order(types.SimpleNamespace(seed=0, log=str(tmp_path / "log.json")), folder)
    (h,) = [json.loads(x) for x in (folder / "coverage_order.jsonl").read_text(encoding="utf-8").splitlines()]
    by_site = {c["site"]: c["url"] for c in h["candidates"]}
    assert sorted(by_site) == ["a.com", "b.com", "c.com", "export.com"]
    assert by_site["a.com"] == "https://a.com/2" and by_site["export.com"] == "https://export.com/x"


def test_pages_are_fetched_until_two_load_and_a_page_already_fetched_is_not_fetched_again(tmp_path, monkeypatch):
    folder = _folder(tmp_path)
    cov.order(types.SimpleNamespace(seed=0, log=str(tmp_path / "log.json")), folder)
    (h,) = [json.loads(x) for x in (folder / "coverage_order.jsonl").read_text(encoding="utf-8").splitlines()]
    fetched = []

    def fake_page_of(url, out, timeout):
        fetched.append(url)
        return {"page": "read", "page_bytes": 10} if "c.com" not in url else {"page": "gone", "reason": "404",
                                                                              "page_bytes": 0}
    monkeypatch.setattr(cov, "page_of", fake_page_of)
    cov.fetch(types.SimpleNamespace(threads=1, timeout=1, log=str(tmp_path / "log.json")), folder)
    assert "https://export.com/x" not in fetched                     # gone in the first read: never asked again
    (done,) = [json.loads(x) for x in (folder / "coverage_done.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(done["read"]) == 2
    order = [c["url"] for c in h["candidates"] if c["url"] != "https://export.com/x"]
    assert fetched == order[:len(fetched)] and len(fetched) <= 3       # in the seed's order, stopping at 2 loaded
    cov.fetch(types.SimpleNamespace(threads=1, timeout=1, log=str(tmp_path / "log.json")), folder)
    assert len(fetched) <= 3                                          # resumed: a finished happening is skipped


def test_the_count_reads_every_episode_of_a_happening_with_the_page_s_own_site(tmp_path):
    from cascades_causes_0134 import pooled
    folder = _folder(tmp_path)
    _write(folder / "coverage_read.jsonl", [{"key": "k1", "site": "a.com", "b_day": "2020-01-02", "page": "read"}])
    _write(folder / "coverage_done.jsonl", [{"b": "h1", "read": ["k1"], "tried": 1, "sites": 4}])
    picks, reads = pooled(folder, "coverage")
    assert sorted((p["link"], p["episode"], p["key"], p["site"]) for p in picks) == \
        [("L1", 0, "k1", "a.com"), ("L2", 3, "k1", "a.com")]
    assert reads["k1"]["path"].parent.name == "pages_c"


def test_archived_pages_join_only_the_coverage_archive_count_and_stay_marked(tmp_path):
    from cascades_causes_0134 import pooled
    folder = _folder(tmp_path)
    _write(folder / "coverage_read.jsonl", [{"key": "k1", "site": "a.com", "b_day": "2020-01-02", "page": "read"}])
    _write(folder / "coverage_done.jsonl", [{"b": "h1", "read": ["k1"], "tried": 4, "sites": 4}])
    _write(folder / "archive_read.jsonl", [{"key": "k2", "site": "b.com", "page": "read", "archived": True}])
    _write(folder / "archive_done.jsonl", [{"b": "h1", "live": ["k1"], "archived": ["k2"]}])
    live, _ = pooled(folder, "coverage")
    both, reads = pooled(folder, "coverage_archive")
    assert {p["key"] for p in live} == {"k1"} and {p["key"] for p in both} == {"k1", "k2"}
    assert reads["k2"]["archived"] and reads["k2"]["path"].parent.name == "pages_a"
