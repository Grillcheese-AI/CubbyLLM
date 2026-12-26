"""Order 0134, step 4 (item 11 through GDELT's mentions): an event's reports are its web mentions published before the
cutoff, one a site (its most confident), at most two sites (validation/cascades_mentions_0134.py)."""
import io
import pathlib
import sys
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import cascades_mentions_0134 as cm  # noqa: E402


def mention(gid, url, conf, time="20240306001500", kind="1", sentence="3", raw="1"):
    r = [""] * 16
    r[0], r[1], r[2], r[3], r[4], r[5] = str(gid), "20240306001500", time, kind, (url.split("/") + ["", "", "src"])[2], url
    r[6], r[10], r[11] = sentence, raw, str(conf)
    return r


def zipped(rows) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("20240306001500.mentions.CSV", "\n".join("\t".join(r) for r in rows))
    return buf.getvalue()


def test_web_mentions_before_the_cutoff_only_and_one_a_site():
    body = zipped([mention(1, "https://www.bbc.co.uk/a", 40), mention(1, "https://news.bbc.co.uk/b", 90),
                   mention(1, "https://apnews.com/c", 60), mention(1, "BBC Monitoring citation", 100, kind="2"),
                   mention(1, "https://late.com/d", 100, time="20260102000000"), mention(2, "https://x.com/e", 80)])
    got = cm.mentions_in(body, {1})
    assert set(got) == {1}
    assert sorted(m["url"] for m in got[1]) == ["https://apnews.com/c", "https://news.bbc.co.uk/b",
                                                "https://www.bbc.co.uk/a"]       # no citation, nothing after 2026
    two = cm.two_sites(got[1], np.random.default_rng(0))
    assert {m["url"] for m in two} == {"https://news.bbc.co.uk/b", "https://apnews.com/c"}   # bbc's most confident
    three = got[1] + [{"url": "https://lemonde.fr/f", "site": "lemonde.fr", "time": "20240306001500", "sentence": 1,
                       "raw": 1, "conf": 10}]
    assert len(cm.two_sites(three, np.random.default_rng(0))) == 2
    assert cm.key_of("https://apnews.com/c") == cm.key_of("https://apnews.com/c") != cm.key_of("https://apnews.com/d")
