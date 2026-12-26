"""Order 0134, step 4, item 11's archived copies (Cowork's three conditions, 2026-12-16): the Internet Archive only, a
capture taken before 2026, within the Archive's asked pace (one request at a time, 429 waited on, three in a row
stop); only gone pages of happenings short of 2 live reports are looked for; each page read is marked archived."""
from __future__ import annotations

import json
import pathlib
import sys
import types
import urllib.parse

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import cascades_archive_0134 as arc_mod  # noqa: E402
from cubby_serve.sources.safe_fetch import Refused  # noqa: E402


def _write(path: pathlib.Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


class Fake:
    def __init__(self, captures: dict, final=None, throttle: int = 0):
        self.captures, self.final, self.throttle, self.urls, self.sleeps = captures, final or {}, throttle, [], []

    def fetch(self, url, timeout, robots):
        self.urls.append(url)
        if url.endswith("/robots.txt"):
            return {"body": b"User-agent: *\nDisallow: /save\n"}
        if self.throttle:
            self.throttle -= 1
            raise Refused("the page answered 429")
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        assert q["to"] == ["20251231235959"] and q["filter"] == ["statuscode:200"] and not robots
        ts = self.captures.get(q["url"][0])
        return {"body": f"{ts} {q['url'][0]}\n".encode() if ts else b""}

    def read(self, url, out, timeout, robots):
        self.urls.append(url)
        assert not robots and "id_/" in url
        return {"page": "read", "page_bytes": 5, "final_url": self.final.get(url, url)}

    def archive(self, pause=0.0):
        return arc_mod.Archive(pause, 1, fetch=self.fetch, read=self.read, sleep=self.sleeps.append)


def _folder(tmp_path: pathlib.Path) -> pathlib.Path:
    cands = [{"key": k, "url": f"https://{k}.com/p", "site": f"{k}.com"} for k in ("a", "b", "c", "d")]
    _write(tmp_path / "coverage_order.jsonl", [{"b": "h1", "b_day": "2019-05-01", "candidates": cands},
                                               {"b": "h2", "b_day": "2019-05-02", "candidates": cands[:2]}])
    _write(tmp_path / "coverage_read.jsonl", [{"key": "a", "page": "read"}, {"key": "b", "page": "gone"},
                                              {"key": "c", "page": "gone"}, {"key": "d", "page": "gone"}])
    _write(tmp_path / "coverage_done.jsonl", [{"b": "h1", "read": ["a"], "tried": 4, "sites": 4},
                                              {"b": "h2", "read": ["a", "x"], "tried": 2, "sites": 2}])
    return tmp_path


def test_only_gone_pages_of_short_happenings_are_looked_for_each_marked_archived(tmp_path):
    folder = _folder(tmp_path)
    fake = Fake({"https://c.com/p": "20190502101010", "https://d.com/p": "20190601000000"})
    arc_mod.fetch(types.SimpleNamespace(log=str(tmp_path / "log.json")), folder, fake.archive())
    done = [json.loads(x) for x in (folder / "archive_done.jsonl").read_text(encoding="utf-8").splitlines()]
    assert done == [{"b": "h1", "live": ["a"], "archived": ["c"]}]          # h2 had 2 live reports: not looked at
    recs = {json.loads(x)["key"]: json.loads(x) for x in (folder / "archive_read.jsonl").read_text().splitlines()}
    assert set(recs) == {"b", "c"} and recs["b"]["reason"] == "no capture before 2026"     # d: never needed
    assert recs["c"]["archived"] and recs["c"]["snapshot"] == "20190502101010"
    assert "https://web.archive.org/web/20190502101010id_/https://c.com/p" in fake.urls
    assert sum(u.endswith("/robots.txt") for u in fake.urls) == 1                          # read once


def test_a_capture_that_leaves_the_archive_or_is_from_2026_is_gone(tmp_path):
    folder = _folder(tmp_path)
    snap = "https://web.archive.org/web/20190502101010id_/https://b.com/p"
    fake = Fake({"https://b.com/p": "20190502101010", "https://c.com/p": "20190502101010"},
                final={snap: "https://web.archive.org/web/20260105000000id_/https://b.com/p",
                       snap.replace("b.com", "c.com"): "https://c.com/p"})
    arc_mod.fetch(types.SimpleNamespace(log=str(tmp_path / "log.json")), folder, fake.archive())
    recs = [json.loads(x) for x in (folder / "archive_read.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["page"] for r in recs][:2] == ["gone", "gone"]


def test_429_is_waited_on_and_three_in_a_row_stop_the_run_resumable(tmp_path):
    folder = _folder(tmp_path)
    fake = Fake({"https://b.com/p": "20190502101010"}, throttle=3)
    arc_mod.fetch(types.SimpleNamespace(log=str(tmp_path / "log.json")), folder, fake.archive())
    log = json.loads((tmp_path / "log.json").read_text(encoding="utf-8"))
    assert log["stopped"].startswith("three 429s") and fake.sleeps.count(60.0) == 1 and 120.0 in fake.sleeps
    assert not (folder / "archive_done.jsonl").read_text(encoding="utf-8")     # h1 not finished: read again later


def test_the_pace_one_request_after_another_with_the_pause_between():
    fake = Fake({})
    t = [0.0]
    a = arc_mod.Archive(1.5, 1, fetch=fake.fetch, read=fake.read, sleep=lambda s: t.append(s))
    a.capture("https://x.com/p")
    assert a.requests == 2 and all(s <= 1.5 for s in t)


@pytest.mark.parametrize("final", ["https://web.archive.org/web/20251231235959id_/https://b.com/p"])
def test_the_last_second_of_2025_is_kept(tmp_path, final):
    folder = _folder(tmp_path)
    snap = "https://web.archive.org/web/20251231235959id_/https://b.com/p"
    fake = Fake({"https://b.com/p": "20251231235959"}, final={snap: final})
    arc_mod.fetch(types.SimpleNamespace(log=str(tmp_path / "log.json")), folder, fake.archive())
    (r,) = [json.loads(x) for x in (folder / "archive_read.jsonl").read_text(encoding="utf-8").splitlines()][:1]
    assert r["page"] == "read" and r["archived"]
