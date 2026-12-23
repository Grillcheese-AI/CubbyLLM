"""cubby_serve/client_mode.py -- client mode (order 0140, ``CB_CLIENT_MODE=1``; off by default): the box answers only
from what it holds, refuses every connection out, and keeps a log a firm reads.

    before(args)   at boot, before the brain is built: the lookups the firm did not turn on are off (the live Wikidata
                   source becomes the offline one, ``--web off`` and no link reports, no news source or poller), the
                   harness is mounted (one door: every turn a frame, a budget and a ledger row), and the egress guard
                   (``cubby_serve.egress``) is installed.
    after(brain)   once booted: the guard writes its refusals into the harness's ledger; the firm's worlds are read for
                   the screen.
    lookup(name, sent)   around each lookup's call (``cubby_serve.sources``): a lookup the firm did not name is refused
                   before it is tried; one that would send the firm's own text is refused; every call is a ledger row
                   with what was sent (the URL; a header's value never); the guard lets its connections out, on this
                   thread, while it runs.

``CB_CLIENT_LOOKUPS``: the lookups a firm turned on, by name (``wikidata``, ``web``, ``news``); none by default.
``CB_CLIENT_ALLOW``: the firm's own network (``cubby_serve.egress``). ``CB_CLIENT_WORLDS``: the worlds that hold the
firm's files (order 0139's; their text is never sent, ``client_screen``).

Off: ``on()`` is False, ``lookup`` is an empty context, the guard is never imported.

Wired: WIRED (``cubby_serve.cli.boot``; ``cubby_serve.sources.http`` and ``safe_fetch``).
"""
from __future__ import annotations

import contextlib
import os
import urllib.parse

__wiring__ = "WIRED"

FLAG, LOOKUPS_ENV, WORLDS_ENV = "CB_CLIENT_MODE", "CB_CLIENT_LOOKUPS", "CB_CLIENT_WORLDS"
LOOKUPS = ("wikidata", "web", "news")
HOSTS = {"wikidata": ("www.wikidata.org", "wikidata.org", "query.wikidata.org"),   # its host goes on the allow list
         "web": None, "news": None}                         # None: the pages and feeds it reads, while its call runs
STATE = {"brain": None, "screen": None, "n_texts": -1}


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def lookups() -> set[str]:
    got = {x.strip().lower() for x in os.environ.get(LOOKUPS_ENV, "").split(",") if x.strip()}
    bad = got - set(LOOKUPS)
    if bad:
        raise ValueError(f"{LOOKUPS_ENV}: unknown lookups {sorted(bad)}; the names are {LOOKUPS}")
    return got


def firm_worlds() -> list[str]:
    return [x.strip() for x in os.environ.get(WORLDS_ENV, "").split(",") if x.strip()]


def before(args, log=print) -> None:
    """The boot's arguments in client mode (nothing when off)."""
    if not on():
        return
    named = lookups()
    if getattr(args, "ask", None) == "wikidata" and "wikidata" not in named:
        args.ask = "wikidata-offline"
    if "web" not in named:
        args.web = "off"
        os.environ["CB_WEB_REPORT"] = "0"                    # a link the user gives is not fetched
    if "news" not in named:
        args.news, args.news_archive = False, None
    if getattr(args, "harness", None) is None:
        args.harness = ""                                    # one door: the dev config, signed here
    from cubby_serve import egress
    egress.install()
    log(f"client mode: nothing leaves the building; lookups on: {', '.join(sorted(named)) or 'none'}; "
        f"the firm's network: {os.environ.get(egress.ALLOW_ENV) or 'loopback only'}")


def after(brain, log=print) -> None:
    """Once booted: refusals go to the harness's ledger; the firm's worlds are read for the screen."""
    if not on():
        return
    from cubby_serve import egress
    harness = getattr(brain, "harness", None)
    egress.attach(getattr(harness, "ledger", None))
    STATE["brain"] = brain
    _screen()
    log(f"client mode: the harness's ledger logs every turn, lookup and refusal "
        f"({egress.stats()['refused']} refused at boot)")


def _texts() -> list[str]:
    brain, out = STATE["brain"], []
    worlds = getattr(brain, "worlds", None) or {}
    for name in firm_worlds():
        w = worlds.get(name) if hasattr(worlds, "get") else None
        out.extend(str(t) for t in (getattr(getattr(w, "raw", w), "texts", None) or []))
    return out


def _screen():
    """The firm's text, as the screen reads it (rebuilt when the firm's worlds grew)."""
    from cubby_serve import client_screen
    texts = _texts()
    if STATE["screen"] is None or len(texts) != STATE["n_texts"]:
        STATE["screen"], STATE["n_texts"] = client_screen.Screen(texts), len(texts)
    return STATE["screen"]


def sent_text(url: str) -> str:
    """What a lookup sends that could be the firm's: the URL's path and its query's values (not the host, not the
    names of the parameters)."""
    u = urllib.parse.urlsplit(url)
    vals = [v for _, v in urllib.parse.parse_qsl(u.query, keep_blank_values=False)]
    return " ".join([urllib.parse.unquote_plus(u.path)] + vals)


@contextlib.contextmanager
def lookup(name: str, url: str, headers: dict | None = None):
    """Around one lookup's call; off: nothing."""
    if not on():
        yield
        return
    from cubby_serve import egress
    host = urllib.parse.urlsplit(url).hostname
    sent = {"url": url, **({"headers": sorted(headers)} if headers else {})}
    if name not in lookups():
        egress.log("lookup", name, sent, False, "refused: off")
        egress.refuse(host, None, f"the {name} lookup is off in client mode")
    hit = _screen().hits(sent_text(url))
    if hit:
        egress.log("lookup", name, {"url": "(withheld: the firm's text)", "matched": len(hit)}, False, "refused: firm text")
        egress.refuse(host, None, "the lookup would send the firm's own text")
    egress.log("lookup", name, sent, True, "sent")
    with egress.allowing(name, HOSTS.get(name)):
        yield
