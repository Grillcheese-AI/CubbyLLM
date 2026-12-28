"""Order 0175, item 3 (Cowork 04:50: a manifest plus a scratch folder): a read sees the cache through a manifest of its
files' hashes (``CB_CACHE_PIN``), its fetches go to its own scratch (``CB_CACHE_SCRATCH``), and a file it opens that
the manifest doesn't list, or lists otherwise, is logged and not used. The shared folders are never written."""
from __future__ import annotations

import json
import pathlib

import pytest

from cubbyllm.sources import cache_pin
from cubbyllm.sources.wikidata import WikidataSource
from test_cache_keyed_0175 import Fake, _search


@pytest.fixture
def keyed(monkeypatch):
    monkeypatch.setenv("CB_CACHE_KEYED", "1")
    monkeypatch.delenv(cache_pin.FLAG, raising=False)
    monkeypatch.delenv(cache_pin.SCRATCH, raising=False)
    cache_pin.reset()
    yield
    cache_pin.reset()


def _bytes(root: pathlib.Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def _pin(monkeypatch, data: pathlib.Path, scratch: pathlib.Path) -> pathlib.Path:
    m = data.parent / "manifest.json"
    if not m.exists():
        cache_pin.write_manifest(data, m)
    monkeypatch.setenv(cache_pin.FLAG, str(m))
    monkeypatch.setenv(cache_pin.SCRATCH, str(scratch))
    cache_pin.reset()
    return m


def _seed(data: pathlib.Path, *texts) -> None:
    src = WikidataSource(cache_dir=data / "wikidata_cache", fetch=Fake(), sleep_s=0)
    for t in texts:
        src._get(_search(t))


def test_a_read_sees_the_cache_through_its_manifest(tmp_path, keyed, monkeypatch):
    data = tmp_path / "data"
    _seed(data, "brindlemoor")
    before = _bytes(data)
    _pin(monkeypatch, data, tmp_path / "scratch")
    fake = Fake()
    src = WikidataSource(cache_dir=data / "wikidata_cache", fetch=fake, sleep_s=0)
    assert src._get(_search("brindlemoor"))["search"][0]["id"] == "Q1" and fake.urls == []   # from the snapshot
    src._get(_search("fennoravia"))                                                        # a miss: fetched
    assert len(fake.urls) == 1 and _bytes(data) == before                                # the shared folders: untouched
    assert any((tmp_path / "scratch").rglob("*.json"))                                   # the fetch: in the scratch
    assert cache_pin.current().summary()["manifest_sha256"] == cache_pin.sha256((data.parent / "manifest.json").read_bytes())


def test_a_reads_fetch_does_not_change_the_next_read(tmp_path, keyed, monkeypatch):
    data = tmp_path / "data"
    _seed(data, "brindlemoor")
    _pin(monkeypatch, data, tmp_path / "scratch1")
    one = Fake()
    WikidataSource(cache_dir=data / "wikidata_cache", fetch=one, sleep_s=0)._get(_search("fennoravia"))
    _pin(monkeypatch, data, tmp_path / "scratch2")                                       # the next read, one snapshot
    two = Fake()
    WikidataSource(cache_dir=data / "wikidata_cache", fetch=two, sleep_s=0)._get(_search("fennoravia"))
    assert len(one.urls) == len(two.urls) == 1                                           # fetched again, not carried


def test_a_file_the_manifest_does_not_list_or_lists_otherwise_is_logged_and_not_used(tmp_path, keyed, monkeypatch):
    data = tmp_path / "data"
    _seed(data, "brindlemoor")
    m = data.parent / "manifest.json"
    cache_pin.write_manifest(data, m)
    _seed(data, "brindlemoor priory")                                                     # another run's write, later
    listed = next(p for p in (data / "wikidata_cache_keyed").glob("*.json")
                  if cache_pin.manifest_name(p) in json.loads(m.read_text(encoding="utf-8"))["files"])
    listed.write_bytes(listed.read_bytes() + b" ")                                        # a listed file, changed
    _pin(monkeypatch, data, tmp_path / "scratch")
    fake = Fake()
    src = WikidataSource(cache_dir=data / "wikidata_cache", fetch=fake, sleep_s=0)
    src._get(_search("brindlemoor"))
    src._get(_search("brindlemoor priory"))
    assert len(fake.urls) == 2                                                            # neither file was used
    got = cache_pin.current().summary()
    assert (got["changed"], got["unlisted"]) == (1, 1)
    log = [json.loads(x) for x in (tmp_path / "scratch" / cache_pin.LOG).read_text(encoding="utf-8").splitlines()]
    assert sorted(x["what"] for x in log) == ["changed", "unlisted"]


def test_a_pin_without_a_scratch_is_refused(tmp_path, keyed, monkeypatch):
    data = tmp_path / "data"
    _seed(data, "brindlemoor")
    m = data.parent / "manifest.json"
    cache_pin.write_manifest(data, m)
    monkeypatch.setenv(cache_pin.FLAG, str(m))
    cache_pin.reset()
    with pytest.raises(RuntimeError, match="CB_CACHE_SCRATCH"):
        WikidataSource(cache_dir=data / "wikidata_cache", fetch=Fake(), sleep_s=0)


def test_a_file_rewritten_in_place_after_the_manifest_does_not_change_a_pinned_read(tmp_path, keyed, monkeypatch):
    """Cowork 05:44 (close the limit): the files a run rewrites while they stay usable -- the tables, the web cache's
    bodies -- are copied into the pin when the manifest is made, so a later rewrite of the live file changes nothing a
    pinned read sees; and a pinned read's time is frozen (a web body's TTL does not run out)."""
    from cubbyllm.sources.web import WebSource
    from cubbyllm.sources.web_search import Hit

    class Backend:
        name, license, calls = "fake", "test: storage permitted", 0

        def search(self, q, n=8):
            Backend.calls += 1
            return [Hit(f"https://example.org/{Backend.calls}", "A page", "")]

    data = tmp_path / "data"
    src = WikidataSource(cache_dir=data / "wikidata_cache", fetch=Fake(), sleep_s=0)
    src._link("Ska is the genre of Lumen", "Q5", vouched=True)
    src._save_links()
    WebSource(Backend(), cache_dir=data / "web_cache")._search("a public query")
    m = data.parent / "manifest.json"
    cache_pin.write_manifest(data, m)
    src._link("Jazz is the genre of Nova", "Q7", vouched=True)                    # later, in place: the table
    src._save_links()
    WebSource(Backend(), cache_dir=data / "web_cache", ttl_s=0)._search("a public query")   # and the web body
    _pin(monkeypatch, data, tmp_path / "scratch")
    pinned = WikidataSource(cache_dir=data / "wikidata_cache", fetch=Fake(), sleep_s=0)
    assert pinned.resolve("Ska", via="Ska is the genre of Lumen")[0] == "Q5"
    got = pinned.resolve("Jazz", via="Jazz is the genre of Nova")
    assert got is None or got[0] != "Q7"                                          # not in the snapshot
    calls = Backend.calls
    w = WebSource(Backend(), cache_dir=data / "web_cache", ttl_s=0)
    assert [h.url for h in w._search("a public query")] == ["https://example.org/1"] and Backend.calls == calls
    assert (cache_pin.current().summary()["changed"], cache_pin.current().summary()["unlisted"]) == (0, 0)


def test_a_relative_pin_is_under_the_data_root(tmp_path, keyed, monkeypatch):
    data = tmp_path / "data"
    _seed(data, "brindlemoor")
    (data / "cache_pins").mkdir()
    cache_pin.write_manifest(data, data / "cache_pins" / "m.json")
    monkeypatch.setenv("CUBBY_DATA", str(data))
    monkeypatch.setenv(cache_pin.FLAG, "cache_pins/m.json")
    monkeypatch.setenv(cache_pin.SCRATCH, str(tmp_path / "s"))
    cache_pin.reset()
    assert cache_pin.current().path == data / "cache_pins" / "m.json"


def test_a_pinned_reads_live_fetches_are_listed_by_request_and_body_hash(tmp_path, keyed, monkeypatch):
    """Cowork 06:09 (live misses): each live fetch of a pinned read is listed for its row, as a request id the two
    reads of one snapshot share and its body's hash; a body served from the snapshot is not a fetch."""
    data = tmp_path / "data"
    _seed(data, "brindlemoor")
    ids = []
    for scratch in ("s1", "s2"):
        _pin(monkeypatch, data, tmp_path / scratch)
        src = WikidataSource(cache_dir=data / "wikidata_cache", fetch=Fake(), sleep_s=0)
        cache_pin.current().take()
        src._get(_search("brindlemoor"))                                              # from the snapshot
        src._get(_search("fennoravia"))                                               # live
        got = cache_pin.current().take()
        assert len(got) == 1 and len(got[0]) == 2
        ids.append(got[0])
    assert ids[0] == ids[1]                                                           # one request, one body
