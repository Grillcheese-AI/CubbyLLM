"""Order 0140, step 2 (nothing out): with the egress guard installed, every client the serving code uses is refused
on an outside address before a packet leaves (TEST-NET-3 addresses and names that are never resolved), each refusal
counted and ledgered; loopback and the firm's own network are allowed; a lookup's hosts only while its call runs.
Off: the serving modules load without the guard, and the socket module is untouched."""
from __future__ import annotations

import errno
import http.client
import http.server
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request

import pytest

from cubby_serve import egress

OUT = "203.0.113.9"                                          # TEST-NET-3: never routed


@pytest.fixture
def guard(monkeypatch, tmp_path):
    from cubbyllm.speech import vault
    from cubby_serve.ledger import Ledger
    monkeypatch.setenv(vault.KEY_ENV, "test-host-key")
    monkeypatch.setenv("CB_CLIENT_MODE", "1")
    led = Ledger(tmp_path / "ledger.db", key=b"k", vm_build="fake-vm")
    egress.install(ledger=led, allow="10.0.0.0/8,files.firm.local")
    try:
        yield led
    finally:
        egress.uninstall()


def _refused(exc) -> bool:
    while exc is not None:
        if isinstance(exc, egress.Refused):
            return True
        exc = getattr(exc, "reason", None) if isinstance(exc, urllib.error.URLError) else exc.__cause__ or exc.__context__
    return False


def test_every_client_is_refused_outside_and_each_refusal_is_a_row(guard):
    tries = {
        "urllib": lambda: urllib.request.urlopen(f"http://{OUT}/", timeout=2),
        "urllib by name": lambda: urllib.request.urlopen("http://example.com/", timeout=2),
        "http.client": lambda: http.client.HTTPConnection(OUT, 80, timeout=2).request("GET", "/"),
        "https": lambda: http.client.HTTPSConnection(OUT, 443, timeout=2).request("GET", "/"),
        "create_connection": lambda: socket.create_connection((OUT, 80), timeout=2),
        "socket.connect": lambda: socket.socket().connect((OUT, 80)),
        "udp sendto": lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", (OUT, 53)),
        "getaddrinfo": lambda: socket.getaddrinfo("example.com", 80),
        "gethostbyname": lambda: socket.gethostbyname("example.com"),
        "gethostbyaddr": lambda: socket.gethostbyaddr(OUT),
    }
    for name, go in tries.items():
        with pytest.raises(Exception) as e:
            go()
        assert _refused(e.value), (name, repr(e.value))
    assert socket.socket().connect_ex((OUT, 80)) == errno.ECONNREFUSED
    st = egress.stats()
    assert st["refused"] == len(tries) + 1 and st["out"] == 0
    assert len(guard.rows("egress")) == len(tries) + 1


def test_asyncio_is_refused_too(guard):
    import asyncio

    async def go():
        await asyncio.wait_for(asyncio.open_connection(OUT, 80), 2)
    with pytest.raises(Exception) as e:
        asyncio.run(go())
    assert _refused(e.value), repr(e.value)


def test_loopback_and_the_firms_network_are_allowed(guard):
    srv = http.server.HTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/", timeout=5) as r:
            assert r.status == 200
    finally:
        srv.server_close()
    st = egress.stats()
    assert st["loopback"] >= 1 and st["out"] == 0 and st["refused"] == 0 and st["out_to"] == {}
    assert egress.permitted("10.1.2.3") and egress.permitted("files.firm.local") and egress.permitted("localhost")
    assert not egress.permitted(OUT) and not egress.permitted("www.wikidata.org")


def test_a_lookups_hosts_only_while_its_call_runs_and_on_its_thread(guard):
    with egress.allowing("wikidata", ["www.wikidata.org"]):
        assert egress.permitted("www.wikidata.org") and not egress.permitted(OUT)
        seen = []
        t = threading.Thread(target=lambda: seen.append(egress.permitted("www.wikidata.org")))
        t.start()
        t.join()
        assert seen == [False]                                # another thread is not inside the lookup
    assert not egress.permitted("www.wikidata.org")
    with egress.allowing("web"):                              # the web: the pages it reads, while it runs
        assert egress.permitted("example.org")
    assert not egress.permitted("example.org")


def test_off_the_serving_modules_load_without_the_guard():
    code = ("import socket, sys; orig = socket.socket.connect, socket.getaddrinfo\n"
            "import cubby_serve.cli, cubby_serve.post, cubby_serve.ledger\n"
            "from cubby_serve.sources import http, safe_fetch\n"
            "f = http.wikidata(); n = http.news()\n"
            "assert f.__qualname__.startswith('fetcher'), f.__qualname__\n"
            "assert 'cubby_serve.egress' not in sys.modules and 'cubby_serve.client_screen' not in sys.modules\n"
            "assert (socket.socket.connect, socket.getaddrinfo) == orig\n"
            "print('ok')")
    env = {k: v for k, v in __import__("os").environ.items() if k != "CB_CLIENT_MODE"}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=120)
    assert out.stdout.strip().endswith("ok"), out.stderr[-2000:]
