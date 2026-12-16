"""Order 0134, step 1f's American Stories: of each article only its date (from the scan's file name) and its headline
are kept; empty headlines, article text, bylines and scans without articles are not."""
from __future__ import annotations

import io
import json
import pathlib
import sys
import tarfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import american_stories_0134 as am  # noqa: E402


def _tar(files: dict) -> io.BytesIO:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, body in files.items():
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            info = tarfile.TarInfo(name)
            info.size = len(raw)
            tar.addfile(info, io.BytesIO(raw))
    buf.seek(0)
    return buf


def test_only_dates_and_headlines_are_kept():
    scan = {"lccn": {"title": "The Paper"}, "full articles": [
        {"full_article_id": 1, "headline": "  RIOT  IN\nTHE SQUARE ", "byline": "B", "article": "TEXT"},
        {"full_article_id": 2, "headline": "", "byline": "", "article": "TEXT"}]}
    rows, counts = am.headlines(am.Counted(_tar({
        "faro_1850/1850-03-04_p1_sn123_1850030401_0001.json": scan,
        "faro_1850/1850-03-05_p1_sn123_x_0001.json": {"scan": "no articles"},
        "faro_1850/broken.json": b"{not json"})))
    assert rows == [["1850-03-04", "RIOT IN THE SQUARE"]]
    assert counts == {"scans": 1, "articles": 2, "unreadable_scans": 1, "headlines": 1}
    assert "TEXT" not in json.dumps(rows) and "The Paper" not in json.dumps(rows)
