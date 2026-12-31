"""Order 0185, item 4: GDELT's gap caught up by a range, run by hand between the hourly polls (synthetic files, no
network). A range takes its stamps not yet taken, oldest first, at most its limit; it never goes past the newest stamp
taken, so an hourly poll after it takes only the new sets; a range after polls retakes nothing; it stops between sets
when told to (the disk line, the pause); it waits for the first hourly poll; it fetches no feed and runs no change scan."""
from __future__ import annotations

import io
import json
import zipfile

from cubby_serve.sources import news
from cubbyllm.sources.news import gdelt as g
from cubbyllm.sources.news import gdelt_range as gr


def _event(eid, a1="", a1c=""):
    r = [""] * 61
    r[0], r[1], r[6], r[7], r[26] = eid, "20261022", a1, a1c, "046"
    return r


def _mention(eid):
    r = [""] * 16
    r[0], r[4] = eid, "x.example"
    return r


def _zip(rows):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("f.CSV", "\n".join("\t".join(r) for r in rows))
    return buf.getvalue()


def _site(stamps, newest, calls):
    files = {}
    for st in stamps:
        files[f"{st}.export.CSV.zip"] = _zip([_event(f"{st}1", "OTTAWA", "CAN"), _event(f"{st}2", "LONDON", "GBR")])
        files[f"{st}.mentions.CSV.zip"] = _zip([_mention(f"{st}1")])
        files[f"{st}.translation.export.CSV.zip"] = _zip([_event(f"{st}9", "MONTREAL", "CAN")])
        files[f"{st}.translation.mentions.CSV.zip"] = _zip([])
    files["lastupdate.txt"] = f"1 x {g.BASE}{newest}.export.CSV.zip".encode()
    files["lastupdate-translation.txt"] = f"1 x {g.BASE}{newest}.translation.export.CSV.zip".encode()

    def fetch(url, timeout=20):
        calls.append(url)
        n = url.rsplit("/", 1)[1]
        return (200, files[n]) if n in files else (404, b"")
    return fetch


DAY = [f"20261023{h:02d}{m:02d}00" for h in range(0, 3) for m in (0, 15, 30, 45)]       # 00:00 .. 02:45, 12 sets
NOW = [f"20261231{h:02d}{m:02d}00" for h in (6, 7) for m in (0, 15, 30, 45)]           # 06:00 .. 07:45


def _taken(root):
    return [l.split()[0] for l in (root / "_taken.txt").read_text(encoding="utf-8").splitlines() if l.strip()]


def _polled(root, calls):
    """The task's first hourly poll at 07:00: the newest set only (nothing taken before)."""
    gd = g.Gdelt(root, _site(DAY + NOW, "20261231070000", calls))
    gd.poll()
    return gd


def test_a_range_takes_its_untaken_stamps_oldest_first_up_to_its_limit(tmp_path):
    calls = []
    _polled(tmp_path, calls)
    gd = g.Gdelt(tmp_path, _site(DAY + NOW, "20261231070000", calls))
    row = gr.poll_range(gd, "20261023000000", "20261023024500", limit=5)
    assert _taken(tmp_path) == ["20261231070000"] + DAY[:5]
    assert row["files"] == 5 and row["left"] == 7 and row["new"] == 10 and row["stopped"] is False
    again = gr.poll_range(g.Gdelt(tmp_path, _site(DAY + NOW, "x", calls)), "20261023000000", "20261023024500", limit=50)
    assert again["files"] == 7 and again["left"] == 0 and _taken(tmp_path)[6:] == DAY[5:]


def test_an_hourly_poll_after_a_range_takes_only_the_new_sets(tmp_path):
    calls = []
    _polled(tmp_path, calls)
    gr.poll_range(g.Gdelt(tmp_path, _site(DAY + NOW, "x", calls)), "20261023000000", "20261023024500", limit=50)
    gd = g.Gdelt(tmp_path, _site(DAY + NOW, "20261231074500", calls))
    assert gd.last() == "20261231070000"                        # the range moved nothing forward
    row = gd.poll()
    assert row["files"] == 3 and _taken(tmp_path)[-3:] == NOW[-3:]


def test_a_range_after_polls_retakes_nothing(tmp_path):
    calls = []
    _polled(tmp_path, calls)
    g.Gdelt(tmp_path, _site(DAY + NOW, "20261231074500", calls)).poll()        # 07:15 .. 07:45
    before = list(_taken(tmp_path))
    n = len(calls)
    row = gr.poll_range(g.Gdelt(tmp_path, _site(DAY + NOW, "x", calls)), "20261231060000", "20261231080000", limit=50)
    assert _taken(tmp_path) == before + NOW[:4]                 # 06:00 .. 06:45 only: the polled sets are not retaken
    assert row["to"] == "20261231074500"                        # never past the newest stamp taken
    assert not any(any(s in c for s in NOW[4:]) for c in calls[n:])


def test_a_range_stops_between_sets_when_told(tmp_path):
    calls = []
    _polled(tmp_path, calls)
    told = iter([False, False, True])
    row = gr.poll_range(g.Gdelt(tmp_path, _site(DAY + NOW, "x", calls)), "20261023000000", "20261023024500", limit=50,
                        stop=lambda: next(told))
    assert row["files"] == 2 and row["stopped"] is True and row["left"] == 10


def test_a_range_waits_for_the_first_hourly_poll(tmp_path):
    calls = []
    row = gr.poll_range(g.Gdelt(tmp_path, _site(DAY, "x", calls)), "20261023000000", "20261023024500")
    assert row["files"] == 0 and "first hourly poll" in row["error"] and calls == []


def test_the_range_run_fetches_no_feed_and_scans_nothing(tmp_path, monkeypatch):
    calls = []
    root = tmp_path / "arch"
    _polled(root / "gdelt", calls)
    m = tmp_path / "feeds.json"
    m.write_text(json.dumps({"feeds": [{"id": "gc", "url": "https://gc.example/atom", "status": "active"}],
                             "gdelt": {"status": "active", "streams": ["en", "translation"]}}), encoding="utf-8")
    from cubbyllm.sources.news import trigger
    monkeypatch.setattr(g, "hdc_known", lambda path: None)                # no world file read by a test
    monkeypatch.setattr(trigger, "scan", lambda *a, **k: (_ for _ in ()).throw(AssertionError("scan ran")))
    row = news.run_range(root, "20261023000000", "20261023004500", manifest=m, limit=50,
                         fetch=_site(DAY + NOW, "x", calls))
    assert row["files"] == 4 and not any("gc.example" in c for c in calls)
    assert not (root / "_polls.jsonl").exists()
    log = [json.loads(l) for l in (root / "gdelt" / "_ranges.jsonl").read_text(encoding="utf-8").splitlines()]
    assert log[-1]["files"] == 4 and log[-1]["from"] == "20261023000000"


def test_the_range_run_honours_the_pause(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "hdc_known", lambda path: None)
    calls = []
    root = tmp_path / "arch"
    _polled(root / "gdelt", calls)
    (root / "PAUSE-NEWS").write_text("", encoding="utf-8")
    n = len(calls)
    row = news.run_range(root, "20261023000000", "20261023004500", fetch=_site(DAY, "x", calls))
    assert row["files"] == 0 and row["stopped"] is True and len(calls) == n
