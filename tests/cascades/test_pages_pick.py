"""Order 0134, step 4 (item 11): the reports picked for a B happening are the GDELT rows that happening merged, reported
before the cutoff, from different sites; a report's URL is read at its gid in its export file
(validation/cascades_pages_0134.py)."""
import datetime as dt
import io
import pathlib
import sys
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import history, mine  # noqa: E402
from cubbyllm.cascades.event import day_of  # noqa: E402
from cubbyllm.cascades.frame import Frame  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402
import cascades_pages_0134 as pages  # noqa: E402

from test_history import row  # noqa: E402

UTC = dt.timezone.utc
CUT = dt.datetime(2024, 3, 8, tzinfo=UTC)


def report(gid, url, **kw):
    r = row(gid, **kw)
    r[60] = url
    return r


def test_a_happening_s_reports_are_its_merged_rows_from_two_sites(tmp_path):
    s = EventStore(tmp_path / "e.sqlite")
    history.take(s.db, [report(1, "https://www.bbc.co.uk/a"), report(2, "https://news.bbc.co.uk/b"),
                        report(3, "https://www.lemonde.fr/c"), report(4, "https://apnews.com/d"),
                        report(5, "https://other.com/e", day="20240304"),             # another day: another happening
                        report(6, "https://late.com/f", added="20240310001500")])     # reported after the cutoff
    f = Frame.from_store(s, CUT, mine.MIN_SOURCES)
    j = int(np.nonzero(f.day == day_of(dt.date(2024, 3, 5)))[0][0])
    b = f.h[j]
    rows = pages.members(s, f, {b.id: j}, int(CUT.timestamp()))
    assert sorted(g for g, _, _ in rows[b.id]) == [1, 2, 3, 4]
    assert {pages.site(h) for _, _, h in rows[b.id]} == {"bbc.co.uk", "lemonde.fr", "apnews.com"}
    got = pages.two_sites(rows[b.id], np.random.default_rng(0))
    assert len(got) == 2 and len({g[3] for g in got}) == 2                      # two reports, two sites
    one = pages.two_sites([(1, 0, "www.bbc.co.uk"), (2, 0, "news.bbc.co.uk")], np.random.default_rng(0))
    assert [g[0] for g in one] == [1]                                          # one site's two hosts: one report


def test_no_look_ahead_a_report_published_after_the_cutoff_is_never_picked(tmp_path):
    """The acceptance's pin, read on 1b (Cowork, 2026-12-14): a link scored after the cutoff gets its count only from
    reports published before it, even a report of the very happening the pick chose."""
    s = EventStore(tmp_path / "e.sqlite")
    history.take(s.db, [report(1, "https://a.com/x"), report(2, "https://late.com/y", added="20240310001500")])
    for cut, gids in ((CUT, [1]), (dt.datetime(2030, 1, 1, tzinfo=UTC), [1, 2])):
        f = Frame.from_store(s, cut, mine.MIN_SOURCES)
        rows = pages.members(s, f, {f.h[0].id: 0}, int(cut.timestamp()))
        assert sorted(g for g, _, _ in rows[f.h[0].id]) == gids


def test_a_report_s_url_is_read_at_its_gid_in_its_export_file():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("20240306001500.export.CSV", "\n".join("\t".join(r) for r in
                                                          [report(7, "https://a.com/x"), report(8, "https://b.com/y")]))
    assert pages.url_at(buf.getvalue(), 8) == "https://b.com/y"
    assert pages.url_at(buf.getvalue(), 9) is None
