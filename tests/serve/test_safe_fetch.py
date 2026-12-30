"""Order 0093's addendum: a link the user gives is fetched only when it cannot reach this machine or its network.
Pinned: refused by its text (scheme, credentials, a bare IP in any spelling, a port, a shortener, the denylist); refused
by its lookup (any local or private address, a public name pointing at one, an IPv4-mapped loopback); every redirect
checked again (a redirect to a local address refused); the connection goes to the address that was checked; a type
that is not text, a page too large, a robots.txt that disallows: refused; a public page: its bytes and their hash."""
from __future__ import annotations

import hashlib
import socket

import pytest

from cubby_serve.sources import safe_fetch as F

PUBLIC = "93.184.216.34"
DNS = {"example.org": [PUBLIC], "news.example.com": ["151.101.1.67"], "localhost": ["127.0.0.1"],
       "evil.example.net": ["10.0.0.5"], "half.example.net": [PUBLIC, "192.168.1.2"],
       "mapped.example.net": ["::ffff:127.0.0.1"], "cgnat.example.net": ["100.64.0.9"]}


def resolver(host, port, type=None):                       # noqa: A002 -- getaddrinfo's own name
    if host not in DNS:
        raise socket.gaierror("no such host")
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, port)) for a in DNS[host]]


class Resp:
    def __init__(self, status=200, headers=None, body=b""):
        self.status, self._h, self._b = status, {k.lower(): v for k, v in (headers or {}).items()}, body

    def getheader(self, k, default=None):
        return self._h.get(k.lower(), default)

    def read(self, n=-1):
        return self._b if n < 0 else self._b[:n]


class Web:
    """The pages a fake internet serves, by (host, path); every connection it opened, with the address it went to."""

    def __init__(self, pages):
        self.pages, self.opened = pages, []

    def __call__(self, scheme, host, ip, port, timeout):
        web = self

        class Conn:
            def request(self, method, path, headers=None):
                web.opened.append((host, ip, path))
                self.r = web.pages.get((host, path), Resp(404))

            def getresponse(self):
                return self.r

            def close(self):
                pass
        return Conn()


HTML = {"Content-Type": "text/html; charset=utf-8"}


def get(url, pages, **kw):
    web = Web(pages)
    return F.fetch(url, ua="test", resolver=resolver, connect=web, deny=kw.pop("deny", set()), **kw), web


@pytest.mark.parametrize("url,why", [
    ("ftp://example.org/x", "only http and https"), ("file:///etc/passwd", "only http and https"),
    ("https://user:pw@example.org/", "credentials"), ("http://127.0.0.1/", "bare IP"), ("http://[::1]/", "bare IP"),
    ("http://2130706433/", "bare IP"), ("http://0x7f000001/", "bare IP"), ("http://example.org:8080/", "port"),
    ("https://bit.ly/abc", "shortener"), ("https://blocked.example.org/a", "denylist")])
def test_a_link_is_refused_by_its_text(url, why):
    with pytest.raises(F.Refused) as e:
        F.check(url, deny={"blocked.example.org"})
    assert why in e.value.reason


@pytest.mark.parametrize("host", ["localhost", "evil.example.net", "half.example.net", "mapped.example.net",
                                  "cgnat.example.net"])
def test_a_name_that_resolves_to_a_local_or_private_address_is_refused_and_nothing_is_requested(host):
    with pytest.raises(F.Refused) as e:
        get(f"https://{host}/page", {})
    assert "local or private" in e.value.reason


def test_a_redirect_to_a_local_address_is_refused_after_the_first_page():
    pages = {("example.org", "/go"): Resp(302, {"Location": "http://localhost/admin"})}
    with pytest.raises(F.Refused) as e:
        _, web = get("https://example.org/go", pages, robots=False)
    assert "local or private" in e.value.reason
    pages = {("example.org", "/go"): Resp(301, {"Location": "http://10.1.2.3/"})}
    with pytest.raises(F.Refused) as e:
        get("https://example.org/go", pages, robots=False)
    assert "bare IP" in e.value.reason


def test_a_public_page_is_read_from_the_address_that_was_checked():
    body = b"<html><body><p>Hello.</p></body></html>"
    pages = {("example.org", "/robots.txt"): Resp(200, {"Content-Type": "text/plain"}, b"User-agent: *\nAllow: /\n"),
             ("example.org", "/a"): Resp(301, {"Location": "https://news.example.com/b?x=1"}),
             ("news.example.com", "/b?x=1"): Resp(200, HTML, body)}
    got, web = get("https://example.org/a", pages)
    assert got["body"] == body and got["sha256"] == hashlib.sha256(body).hexdigest() and got["hops"] == 1
    assert got["final_url"] == "https://news.example.com/b?x=1"
    assert ("news.example.com", "151.101.1.67", "/b?x=1") in web.opened and ("example.org", PUBLIC, "/a") in web.opened


@pytest.mark.parametrize("resp,why", [
    (Resp(200, {"Content-Type": "image/png"}, b"\x89PNG"), "not a text or HTML"),
    (Resp(200, {**HTML, "Content-Length": "9999999"}, b""), "too large"),
    (Resp(200, HTML, b"x" * 2000), "too large"), (Resp(500, HTML, b""), "answered 500")])
def test_a_type_a_size_or_a_status_is_refused(resp, why):
    with pytest.raises(F.Refused) as e:
        get("https://example.org/p", {("example.org", "/p"): resp}, robots=False, max_bytes=1000)
    assert why in e.value.reason


def test_a_page_cut_off_mid_read_is_refused_not_raised():
    """A page whose body breaks off (a chunked response cut short, a reset) is a page that did not load (order 0134's
    real pages met one: ``IncompleteRead`` escaped the fetcher)."""
    import http.client

    class Cut(Resp):
        def read(self, n=-1):
            raise http.client.IncompleteRead(b"partial")
    with pytest.raises(F.Refused) as e:
        get("https://example.org/p", {("example.org", "/p"): Cut(200, HTML)}, robots=False)
    assert e.value.reason == "the page did not load (IncompleteRead)"


def test_robots_txt_that_disallows_is_refused_and_too_many_redirects_too():
    pages = {("example.org", "/robots.txt"): Resp(200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow: /\n")}
    with pytest.raises(F.Refused) as e:
        get("https://example.org/p", pages)
    assert "robots" in e.value.reason
    loop = {("example.org", "/p"): Resp(302, {"Location": "/p"})}
    with pytest.raises(F.Refused) as e:
        get("https://example.org/p", loop, robots=False)
    assert "too many redirects" in e.value.reason


def test_the_denylist_file_is_read_and_absent_means_empty(tmp_path):
    p = tmp_path / "deny.txt"
    p.write_text("# Nick's list\nbad.example.org\n.worse.example  # a domain\n", encoding="utf-8")
    assert F.denylist(p) == {"bad.example.org", "worse.example"}
    assert F.denylist(tmp_path / "none.txt") == set()
    with pytest.raises(F.Refused):
        F.check("https://www.worse.example/x", deny=F.denylist(p))
