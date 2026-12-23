"""Order 0140, steps 3 and 4: lookups off by default in client mode, one turned on by name (its host allowed only
while its call runs, every call a row with what was sent, the firm's text never sent); the hash-chained ledger (an
edited line, a row taken out, caught) and the summary a firm reads (its counts are the ledger's)."""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import urllib.parse
from types import SimpleNamespace

import pytest

from cubby_serve import audit, client_mode, egress

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIRM = ["Dupont Industries signed the lease for 14 rue des Lilas on 3 March.",
        "Matter 2024-0173: the claim of Martin Logistique against its insurer, filed in Lyon."]
PLANTED = ["dupont", "lilas", "logistique", "2024 0173", "martin"]


@pytest.fixture
def mode(monkeypatch, tmp_path):
    from cubbyllm.speech import vault
    from cubby_serve.ledger import Ledger
    monkeypatch.setenv(vault.KEY_ENV, "test-host-key")
    monkeypatch.setenv("CB_CLIENT_MODE", "1")
    monkeypatch.setenv("CB_CLIENT_WORLDS", "firm")
    monkeypatch.delenv("CB_CLIENT_LOOKUPS", raising=False)
    led = Ledger(tmp_path / "ledger.db", key=b"k", vm_build="fake-vm")
    egress.install(ledger=led, allow="")
    brain = SimpleNamespace(harness=SimpleNamespace(ledger=led), worlds={"firm": SimpleNamespace(texts=list(FIRM))})
    client_mode.STATE.update(brain=None, screen=None, n_texts=-1)
    client_mode.after(brain, log=lambda m: None)
    try:
        yield led
    finally:
        egress.uninstall()
        client_mode.STATE.update(brain=None, screen=None, n_texts=-1)


def _wd(search: str) -> str:
    return "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "wbsearchentities", "search": search, "language": "en", "format": "json"})


def _sent(led) -> list[str]:
    return [json.loads(led.get(r["hash"])["input"])["url"] for r in led.rows("lookup") if r["verdict"] == "sent"]


def test_boot_turns_off_every_lookup_the_firm_did_not_name(mode, monkeypatch):
    args = argparse.Namespace(ask="wikidata", web="auto", news=True, news_archive="x", harness=None)
    client_mode.before(args, log=lambda m: None)
    assert (args.ask, args.web, args.news, args.news_archive, args.harness) == ("wikidata-offline", "off", False, None, "")
    monkeypatch.setenv("CB_CLIENT_LOOKUPS", "wikidata")
    args = argparse.Namespace(ask="wikidata", web="auto", news=False, news_archive=None, harness=None)
    client_mode.before(args, log=lambda m: None)
    assert args.ask == "wikidata" and args.web == "off"
    monkeypatch.setenv("CB_CLIENT_LOOKUPS", "wikidata,telemetry")
    with pytest.raises(ValueError):
        client_mode.lookups()


def test_a_lookup_that_is_off_is_refused_before_it_is_tried(mode):
    from cubby_serve.sources import http, safe_fetch
    tried = []
    f = http.named("wikidata", lambda url: tried.append(url))
    with pytest.raises(egress.Refused):
        f(_wd("Marie Curie"))
    assert http.web("https://example.org/") is None
    with pytest.raises(safe_fetch.Refused):
        safe_fetch.fetch("https://example.org/")
    assert tried == [] and [r["verdict"] for r in mode.rows("lookup")] == ["refused: off"] * 3


def test_one_lookup_on_reaches_its_host_only_and_never_sends_the_firms_text(mode, monkeypatch):
    monkeypatch.setenv("CB_CLIENT_LOOKUPS", "wikidata")
    from cubby_serve.sources import http
    seen = []
    f = http.named("wikidata", lambda url: seen.append((egress.permitted("www.wikidata.org"), egress.permitted("example.org"))))
    asks = ["Marie Curie", "capital of France", "Dupont Industries", "Martin", "lease rue des Lilas", "Ada Lovelace",
            "matter 2024-0173", "Lyon"]
    outcome = {}
    for a in asks:
        try:
            f(_wd(a))
            outcome[a] = "sent"
        except egress.Refused:
            outcome[a] = "refused"
    assert outcome == {"Marie Curie": "sent", "capital of France": "sent", "Dupont Industries": "refused",
                       "Martin": "refused", "lease rue des Lilas": "refused", "Ada Lovelace": "sent",
                       "matter 2024-0173": "refused", "Lyon": "refused"}
    assert seen == [(True, False)] * 3                       # its host, not another, while it ran
    sent = _sent(mode)
    assert len(sent) == 3
    for url in sent:                                          # no payload holds the firm's text
        words = " ".join(client_mode.sent_text(url).lower().replace("-", " ").split())
        assert not any(p in words for p in PLANTED), url
    withheld = [json.loads(mode.get(r["hash"])["input"]) for r in mode.rows("lookup") if r["verdict"] == "refused: firm text"]
    assert len(withheld) == 5 and all(w["url"] == "(withheld: the firm's text)" for w in withheld)


def test_the_chain_verifies_and_catches_an_edited_line(mode):
    for i in range(5):
        mode.record(f"p{i}", name=f"n{i}", kind="turn", fn="task", input=f"q{i}", expected=None, got="g", ok=True,
                    verdict="answered")
    assert mode.verify_chain()["ok"]
    for sql, why in [("UPDATE certifications SET verdict = 'refused' WHERE name = 'n2'", "link"),
                     ("UPDATE certifications SET name = 'nX' WHERE name = 'n3'", "fields"),
                     ("UPDATE certifications SET program = 'other' WHERE name = 'n1'", "program"),
                     ("DELETE FROM certifications WHERE name = 'n4'", "taken out")]:
        mode.db.execute("SAVEPOINT s")
        mode.db.execute(sql)
        got = mode.verify_chain()
        mode.db.execute("ROLLBACK TO s")
        mode.db.execute("RELEASE s")
        assert not got["ok"] and why in got["why"], (sql, got)
    mode.db.execute("DELETE FROM chain WHERE seq = 3")
    assert "link" in mode.verify_chain()["why"]


def test_the_summary_counts_are_the_ledgers(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("_t_doors_0140", ROOT / "tests/serve/test_doors_0140.py")
    d = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d)
    monkeypatch.setenv("CB_CLIENT_MODE", "1")
    monkeypatch.setenv("CB_CLIENT_WORLDS", "firm")
    monkeypatch.setenv("CB_CLIENT_LOOKUPS", "wikidata")
    h, led = d._make(tmp_path, monkeypatch)                  # a chained ledger: client mode is on
    assert led.chained
    egress.install(ledger=led, allow="")
    try:
        from cubby_serve import post
        for q, ans, world in [("when was x?", "1683", None), ("when was y?", None, None), ("when was z?", "z", "firm")]:
            loop = d.Loop(answer=ans)
            if world:
                loop.ask = lambda text, _a=loop.ask, **kw: dict(_a(text, **kw), world="firm")
            post._board_turn(None, d._brain(h, loop), q, {})
        post._board_turn(None, d._brain(h, d.Loop()), "hello", {})
        from cubby_serve.sources import http
        http.named("wikidata", lambda url: None)(_wd("Marie Curie"))
        for _ in range(2):
            with pytest.raises(Exception):
                __import__("socket").create_connection(("203.0.113.9", 80), timeout=2)
    finally:
        egress.uninstall()
    s = audit.summary(led, "", ["firm"])
    assert s["chain"]["ok"] and s["turns"] == 4 and s["by_door"] == {"board": 4}
    assert s["by_world"] == {"public knowledge": 1, "conversation": 1, "the firm's files": 1, "I don't know": 1}
    assert s["lookups"] == {"wikidata": 1} and s["lookup_hosts"] == {"wikidata": {"www.wikidata.org": 1}}
    assert s["connections_refused"] == 2 == len(led.rows("egress")) and s["refused_hosts"] == {"203.0.113.9": 2}
    assert audit.main(["--ledger", str(tmp_path / "ledger.db")]) == 0
    led.db.execute("UPDATE certifications SET verdict = 'answered' WHERE kind = 'egress'")
    led.db.commit()
    assert audit.main(["--ledger", str(tmp_path / "ledger.db")]) == 1
    assert "BROKEN" in audit.text(audit.summary(led, "", ["firm"]))


def test_the_same_refusal_in_a_later_boot_is_counted_again(mode):
    """A row is one decision (content-addressed): the guard's first refusal of an address in each boot is the same row.
    The chain has a link per event, and the summary counts links, so the second boot's refusal is not lost."""
    for _boot in range(2):
        mode.record('egress:1|{"host": "203.0.113.9"}', name="egress:1", kind="egress", fn="connect",
                    input='{"host": "203.0.113.9"}', expected=None, got=None, ok=False, verdict="refused: not allowed")
    assert len(mode.rows("egress")) == 1 and mode.verify_chain()["links"] == 2
    s = audit.summary(mode, "", ["firm"])
    assert s["connections_refused"] == 2 and s["refused_hosts"] == {"203.0.113.9": 2}
    assert s["counted"] == "links"
