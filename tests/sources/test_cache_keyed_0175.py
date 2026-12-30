"""Order 0175, item 1 (``CB_CACHE_KEYED=1``): no asker's words on disk. Pinned, on made cases:
- a search is filed under a keyed hash in a new folder beside the old cache, and its body keeps no searched text;
- the old cache is only read: a hit there is served, a torn file there is a miss and stays where it is, and nothing
  in the old folder changes;
- the name table's and the clarify ledger's keys are hashed too, the old tables are read, and a reboot finds both;
- the web source's cache keeps no query text (its files, its archive of searches);
- off, the cache is written as before."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import urllib.parse

import pytest

from cubbyllm.sources.wikidata import WikidataSource

ASKED = "the abbey of brindlemoor"            # the asker's words: no item carries them
NONE = "fennoravia"                           # a search with no hit


def _ent(qid, label):
    return {"id": qid, "labels": {"en": {"language": "en", "value": label}}, "claims": {}}


class Fake:
    """Wikidata as the API answers: a search echoes its text in ``searchinfo``; a hit's match is the item's label."""

    def __init__(self):
        self.ents = {"Q1": _ent("Q1", "Brindlemoor Priory")}
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        if q["action"] == "wbsearchentities":
            hits = [{"id": "Q1", "label": "Brindlemoor Priory", "match": {"type": "label", "text": "Brindlemoor Priory"}}] \
                if "brindlemoor" in q["search"].lower() else []
            return json.dumps({"searchinfo": {"search": q["search"]}, "search": hits, "success": 1}).encode()
        return json.dumps({"entities": {i: self.ents.get(i, {"id": i, "missing": ""}) for i in q["ids"].split("|")},
                           "success": 1}).encode()


def _search(text):
    return {"action": "wbsearchentities", "search": text, "language": "en", "limit": 5}


def _old_name(params):
    p = dict(params, format="json")
    return hashlib.sha256(urllib.parse.urlencode(sorted(p.items())).encode()).hexdigest()[:24] + ".json"


def _words_on_disk(root: pathlib.Path, words) -> list:
    """Every file under root holding one of the words, as written or as JSON escapes it."""
    found = []
    forms = {w.lower() for w in words} | {json.dumps(w)[1:-1].lower() for w in words}
    for p in root.rglob("*"):
        if p.is_file():
            body = p.read_bytes().decode("utf-8", "replace").lower()
            found += [(p.name, w) for w in forms if w in body]
    return found


def _snapshot(d: pathlib.Path) -> dict:
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in d.iterdir()}


@pytest.fixture
def keyed(monkeypatch):
    monkeypatch.setenv("CB_CACHE_KEYED", "1")


def test_a_search_keeps_no_asked_words(tmp_path, keyed):
    fake = Fake()
    src = WikidataSource(cache_dir=tmp_path / "wikidata_cache", fetch=fake, sleep_s=0)
    got = src._get(_search(ASKED))
    assert [h["id"] for h in got["search"]] == ["Q1"]
    assert src._get(_search(NONE))["search"] == []
    assert _words_on_disk(tmp_path, [ASKED, NONE]) == []
    assert not list((tmp_path / "wikidata_cache").iterdir())            # nothing new in the old folder
    assert list((tmp_path / "wikidata_cache_keyed").glob("*.json"))
    n = len(fake.urls)
    again = WikidataSource(cache_dir=tmp_path / "wikidata_cache", fetch=fake, sleep_s=0)
    assert [h["id"] for h in again._get(_search(ASKED))["search"]] == ["Q1"]
    assert len(fake.urls) == n                                          # read back from the new folder: no fetch


def test_the_old_cache_is_only_read(tmp_path, keyed):
    old = tmp_path / "wikidata_cache"
    old.mkdir()
    hit = {"action": "wbgetentities", "ids": "Q7", "props": "claims", "languages": "en"}
    torn = {"action": "wbgetentities", "ids": "Q1", "props": "claims", "languages": "en"}
    (old / _old_name(hit)).write_text(json.dumps({"entities": {"Q7": _ent("Q7", "Old")}}), encoding="utf-8")
    (old / _old_name(torn)).write_text("{", encoding="utf-8")
    (old / "_links.json").write_text(json.dumps({"x is the genre of y": ["Q7"]}), encoding="utf-8")
    before = _snapshot(old)
    fake = Fake()
    src = WikidataSource(cache_dir=old, fetch=fake, sleep_s=0)
    assert src._get(hit)["entities"]["Q7"]["labels"]["en"]["value"] == "Old" and fake.urls == []
    assert src._get(torn)["entities"]["Q1"]["id"] == "Q1" and len(fake.urls) == 1
    src._link("z is the genre of w", "Q9")
    src._save_links()
    assert _snapshot(old) == before                                     # not one byte, not one rename


def test_the_name_table_and_the_ledger_keep_no_asked_words(tmp_path, keyed):
    old = tmp_path / "wikidata_cache"
    old.mkdir()
    from cubbyllm.reasoning.planner import normalize
    (old / "_links.json").write_text(json.dumps({normalize("Ska is the genre of Lumen"): ["Q5"]}), encoding="utf-8")
    src = WikidataSource(cache_dir=old, fetch=Fake(), sleep_s=0, use_choices=True)
    src._link("Pop is the genre of Lumen", "Q2", vouched=True)
    src._save_links()
    src.choose("my name", "Q2", among=["Q2", "Q3"], asker="someone")
    assert _words_on_disk(tmp_path / "wikidata_cache_keyed", ["my name", "genre of", "lumen"]) == []
    boot = WikidataSource(cache_dir=old, fetch=Fake(), sleep_s=0, use_choices=True)
    assert boot.resolve("Pop", via="Pop is the genre of Lumen")[0] == "Q2"
    assert boot.choices.get(boot._choice_key("my name", ["Q2", "Q3"]))


def test_the_shared_name_table_keeps_only_links_the_items_own_label_vouches_for(tmp_path, keyed):
    """Item 2 (Cowork 05:31): the shared table starts empty -- the old file's links are not read -- and takes a link
    only when the fact's subject is the subject item's own label. A link spelled the asker's way stays in this run's
    memory, never saved."""
    from cubbyllm.reasoning.planner import normalize

    old = tmp_path / "wikidata_cache"
    old.mkdir()
    (old / "_links.json").write_text(json.dumps({normalize("Ska is the genre of Lumen"): ["Q5"]}), encoding="utf-8")
    src = WikidataSource(cache_dir=old, fetch=Fake(), sleep_s=0)
    assert src.resolve("Ska", via="Ska is the genre of Lumen") is None or \
        src.resolve("Ska", via="Ska is the genre of Lumen")[0] != "Q5"        # (a): none of the old links
    src._link("Pop is the genre of Lumen", "Q2", vouched=True)
    src._link("Rock is the genre of my name", "Q3")                          # the asker's spelling
    src._save_links()
    assert src.resolve("Rock", via="Rock is the genre of my name")[0] == "Q3"   # this run: in memory
    saved = json.loads((tmp_path / "wikidata_cache_keyed" / "_links.json").read_text(encoding="utf-8"))
    assert len(saved) == 1 and list(saved.values()) == [["Q2"]]
    boot = WikidataSource(cache_dir=old, fetch=Fake(), sleep_s=0)
    assert boot.resolve("Pop", via="Pop is the genre of Lumen")[0] == "Q2"
    got = boot.resolve("Rock", via="Rock is the genre of my name")
    assert got is None or got[0] != "Q3"
    assert json.loads((old / "_links.json").read_text(encoding="utf-8")) == {normalize("Ska is the genre of Lumen"): ["Q5"]}


def test_off_the_cache_is_written_as_before(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_CACHE_KEYED", raising=False)
    src = WikidataSource(cache_dir=tmp_path / "wikidata_cache", fetch=Fake(), sleep_s=0)
    src._get(_search(ASKED))
    f = tmp_path / "wikidata_cache" / _old_name(_search(ASKED))
    assert json.loads(f.read_text(encoding="utf-8"))["searchinfo"]["search"] == ASKED
    assert not (tmp_path / "wikidata_cache_keyed").exists()


def test_the_web_cache_keeps_no_query_text(tmp_path, keyed):
    from cubbyllm.sources.web import WebSource
    from cubbyllm.sources.web_search import Hit

    class Backend:
        name, license, calls = "fake", "test: storage permitted", 0

        def search(self, q, n=8):
            Backend.calls += 1
            return [Hit("https://example.org/a", "A page", "")]

    w = WebSource(Backend(), cache_dir=tmp_path / "web_cache")
    q = "my neighbour's secret recipe"
    assert [h.url for h in w._search(q)] == ["https://example.org/a"]
    assert [h.url for h in w._search(q)] == ["https://example.org/a"] and Backend.calls == 1
    assert _words_on_disk(tmp_path, [q, "secret recipe"]) == []
    assert not list((tmp_path / "web_cache").iterdir())
    assert os.listdir(tmp_path / "web_cache_keyed")


def test_with_sessions_a_search_is_the_owners_own_in_memory(tmp_path, keyed):
    """Under sessions (0172's SCOPE): A's search writes nothing to disk, B's turn does not see it, A's next turn does;
    and the world's records still go to the shared cache."""
    from collections import OrderedDict
    from types import SimpleNamespace

    from cubby_serve import learned_scope as S
    from cubby_serve.api_sessions import Session

    fake = Fake()
    src = WikidataSource(cache_dir=tmp_path / "wikidata_cache", fetch=fake, sleep_s=0)
    loop = SimpleNamespace(source=SimpleNamespace(sources=[src]))
    brain, held = SimpleNamespace(ask_loop=loop), OrderedDict()
    a, b = Session("ana", None), Session("bo", None)

    def turn(sid, s, params):
        with S.scoped(brain, sid, s, held):
            n = len(fake.urls)
            got = src._get(params)
            return got, len(fake.urls) - n

    assert turn("a", a, _search(ASKED))[1] == 1
    assert turn("b", b, _search(ASKED))[1] == 1                          # B fetches: A's search is not B's
    assert turn("a", a, _search(ASKED))[1] == 0                          # A's own memory kept it
    assert src.keyed.memory is None                                      # off the source after the turn
    assert turn("a", a, {"action": "wbgetentities", "ids": "Q1", "props": "claims", "languages": "en"})[1] == 1
    assert _words_on_disk(tmp_path, [ASKED]) == []
    assert len(list((tmp_path / "wikidata_cache_keyed").glob("*.json"))) == 1   # the record alone, shared


def test_sessions_refuse_the_old_layout(monkeypatch):
    from cubby_serve import learned_scope as S
    monkeypatch.setenv("CB_API_ROLES", "1")
    monkeypatch.delenv("CB_CACHE_KEYED", raising=False)
    with pytest.raises(SystemExit):
        S.refuse_plain_cache()
    monkeypatch.setenv("CB_CACHE_KEYED", "1")
    S.refuse_plain_cache()
    monkeypatch.delenv("CB_API_ROLES")
    monkeypatch.delenv("CB_CACHE_KEYED")
    S.refuse_plain_cache()                                               # without sessions, as before


def test_with_sessions_a_name_link_is_the_owners_own(tmp_path, keyed):
    """Item 2 (sessions): a link A's turn makes is A's, in memory: B's turn does not resolve through it, the shared
    table and its file do not get it, and A's next turn still does. The shared table's links serve everyone."""
    from collections import OrderedDict
    from types import SimpleNamespace

    from cubby_serve import learned_scope as S
    from cubby_serve.api_sessions import Session
    from cubbyllm.reasoning.planner import normalize

    src = WikidataSource(cache_dir=tmp_path / "wikidata_cache", fetch=Fake(), sleep_s=0)
    src._link("Ska is the genre of Lumen", "Q5", vouched=True)                # the shared table's
    loop = SimpleNamespace(source=SimpleNamespace(sources=[src]))
    brain, held = SimpleNamespace(ask_loop=loop), OrderedDict()
    a, b = Session("ana", None), Session("bo", None)
    fact = "Pop is the genre of my name"

    def turn(sid, s, make=False):
        with S.scoped(brain, sid, s, held):
            if make:
                src._link(fact, "Q2")
                src._link("Jazz is the genre of Nova", "Q7", vouched=True)  # the item's own label: shared
                src._save_links()
            got = src.resolve("Pop", via=fact)
            return got[0] if got else None, src.resolve("Ska", via="Ska is the genre of Lumen")[0]

    assert turn("a", a, make=True) == ("Q2", "Q5")
    assert turn("b", b) == (None, "Q5")                                   # B: not A's link; the shared one, yes
    assert turn("a", a) == ("Q2", "Q5")                                   # A's own kept it
    assert src.resolve("Pop", via=fact) is None                           # outside a session: not in the shared table
    assert src.resolve("Jazz", via="Jazz is the genre of Nova")[0] == "Q7"   # a vouched link: everyone's
    saved = json.loads((tmp_path / "wikidata_cache_keyed" / "_links.json").read_text(encoding="utf-8"))
    assert sorted(v for vs in saved.values() for v in vs) == ["Q5", "Q7"]
    assert _words_on_disk(tmp_path, ["my name"]) == []


def test_with_sessions_a_web_fetch_lands_in_the_owners_own_tally(tmp_path, keyed):
    """Cowork 05:26 (the overlay rule): under sessions, what a web fetch tallies is the owner's own: A's first site
    carries to A's second turn, B's turn does not see it, and the shared tally (in memory and on disk) changes only
    outside sessions."""
    from collections import OrderedDict
    from types import SimpleNamespace

    from cubby_serve import learned_scope as S
    from cubby_serve.api_sessions import Session
    from cubbyllm.reasoning.planner import normalize
    from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
    from cubbyllm.sources.web import WebSource
    from cubbyllm.sources.web_search import Hit

    if not PROPERTY_TABLE.exists():
        pytest.skip("needs the built Wikidata property table")

    def page(name):
        ld = {"@context": "https://schema.org", "@type": "Person", "name": name, "nationality": "Canada"}
        return f'<html lang="en"><head><script type="application/ld+json">{json.dumps(ld)}</script></head><body><p>{name}.</p></body></html>'

    a, b = "https://a.one.com/m", "https://b.two.com/m"
    by = {a: page("Marie"), b: page("Marie")}

    class Backend:
        name, license, hits = "fake", "test: storage permitted", []

        def search(self, q, n=8):
            return list(Backend.hits)[:n]

    def http(url, headers=None, timeout_s=15, limit=0):
        return ("text/html; charset=utf-8", by[url].encode("utf-8")) if url in by else None

    w = WebSource(Backend(), cache_dir=tmp_path / "web_cache", http=http, ttl_s=0)
    loop = SimpleNamespace(source=SimpleNamespace(sources=[w]))
    brain, held = SimpleNamespace(ask_loop=loop), OrderedDict()
    ana, bo = Session("ana", None), Session("bo", None)
    k = normalize("Canada is the country of citizenship of Marie")
    tally_file = tmp_path / "web_cache_keyed" / "tally.json"

    def turn(sid, s, site):
        Backend.hits = [Hit(site, "Marie", "")]
        with S.scoped(brain, sid, s, held):
            w.facts("Marie")
            return k in w.held, w.provenance.get(k)

    assert turn("a", ana, a) == (True, "web:one.com")                    # A: one site, held
    assert k not in w.tally and k not in w.held and w.provenance.get(k) is None and not tally_file.exists()
    assert turn("b", bo, b) == (True, "web:two.com")                     # B: A's first site is not B's
    assert turn("a", ana, b) == (False, "web:one.com+web:two.com")       # A: the first site carried, two attest
    assert k not in w.tally and not tally_file.exists()                  # the shared tally: unchanged
    Backend.hits = [Hit(a, "Marie", "")]
    w.facts("Marie")                                                      # outside a session: the shared tally
    assert k in w.tally and k in w.held and tally_file.exists()
