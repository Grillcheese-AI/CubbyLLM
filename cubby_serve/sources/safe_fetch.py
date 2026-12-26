"""cubby_serve/sources/safe_fetch.py -- one page a user's link names, fetched so that no request reaches this machine or
its network (order 0093's addendum, behind ``CB_WEB_REPORT``; Nick: "the url should be filtered to ensure no
poisoning").

The rules, each a refusal with its reason (``Refused.reason``), checked before any byte is read:
- http and https only; no credentials in the URL; the default port only (80 / 443);
- a bare IP address refused (``http://127.0.0.1``, ``http://[::1]``, ``http://2130706433``); a URL shortener refused
  (it hides where it goes); a host on the local denylist refused (``$CUBBY_LINK_DENYLIST`` or
  ``cubby_serve/link_denylist.local.txt``, git-ignored, Nick's to fill: one host or domain a line, ``#`` comments);
- the host resolved first, and refused when ANY of its addresses is not public (loopback, private, link-local,
  multicast, reserved, unspecified, carrier-grade NAT; an IPv4-mapped IPv6 address read as its IPv4): no request to
  this machine's own services (auth, store, vm, brain); the connection then goes to the address that was checked
  (pinned), so a second lookup cannot answer differently;
- every redirect is a new URL, checked again from the top (at most 5);
- robots.txt as the web source reads it (a site that has none, or is down, allows);
- the type: text or HTML only; the size: the source's page cap, refused from ``Content-Length`` before reading, and
  never read past it.
One page, no crawl. ``cubbyllm/`` gets the page's bytes through the fetch the server hands it.

Wired: WIRED (``cubby_serve/link_turn.py``, from the board's turn in ``post.py``, fetches a link the user gives, flag on).
"""
from __future__ import annotations

import hashlib
import http.client
import ipaddress
import os
import pathlib
import re
import socket
import ssl
import urllib.parse
import urllib.robotparser

__wiring__ = "WIRED"

MAX_REDIRECTS = 5
TYPES = ("text/html", "text/plain", "application/xhtml+xml")
SHORTENERS = {"bit.ly", "t.co", "tinyurl.com", "goo.gl", "ow.ly", "is.gd", "buff.ly", "rebrand.ly", "cutt.ly",
              "shorturl.at", "tiny.cc", "lnkd.in", "rb.gy", "t.ly", "s.id", "v.gd", "bl.ink", "short.io", "trib.al",
              "dlvr.it", "ift.tt", "fb.me", "youtu.be", "amzn.to", "shorturl.com", "qr.ae", "soo.gd", "clck.ru"}
DENYLIST = pathlib.Path(__file__).resolve().parents[1] / "link_denylist.local.txt"
_CGNAT = ipaddress.ip_network("100.64.0.0/10")


class Refused(Exception):
    """A link not fetched, and why (said plainly to the user, kept on the record)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def denylist(path: str | os.PathLike | None = None) -> set[str]:
    """The local denylist's hosts and domains (lower case); none when the file is absent."""
    p = pathlib.Path(path or os.environ.get("CUBBY_LINK_DENYLIST") or DENYLIST)
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {ln.split("#")[0].strip().lower().lstrip(".") for ln in lines if ln.split("#")[0].strip()}


def _domain(host: str) -> str:
    from cubbyllm.sources.web_pages import site_of
    return site_of(f"http://{host}/") or host


def _bare_ip(host: str) -> bool:
    """An address written as the host: dotted, bracketed IPv6, or a number the resolver would read as one."""
    if ":" in host or re.fullmatch(r"[0-9.]+", host) or re.fullmatch(r"0x[0-9a-f.x]+", host):
        return True
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def check(url: str, deny: set[str] | None = None) -> urllib.parse.SplitResult:
    """The URL taken apart, or ``Refused`` (no lookup, no request: the rules a URL is refused on by its text)."""
    sp = urllib.parse.urlsplit((url or "").strip())
    if sp.scheme not in ("http", "https"):
        raise Refused("only http and https links")
    if sp.username or sp.password or "@" in sp.netloc:
        raise Refused("a link with credentials in it")
    host = (sp.hostname or "").lower().rstrip(".")
    if not host:
        raise Refused("a link with no host")
    if _bare_ip(host):
        raise Refused("a bare IP address")
    try:
        port = sp.port
    except ValueError:
        raise Refused("a malformed port") from None
    if port not in (None, 80, 443):
        raise Refused("a port other than 80 or 443")
    if _domain(host) in SHORTENERS or host in SHORTENERS:
        raise Refused("a URL shortener (it hides where it goes)")
    deny = denylist() if deny is None else deny
    if host in deny or _domain(host) in deny or any(host.endswith("." + d) for d in deny):
        raise Refused("a site on the local denylist")
    return sp


def public(addr: str) -> bool:
    """True only for an address on the public internet."""
    ip = ipaddress.ip_address(addr.split("%")[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if isinstance(ip, ipaddress.IPv4Address) and ip in _CGNAT:
        return False
    return ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
                                 or ip.is_reserved or ip.is_unspecified)


def resolve(host: str, port: int, resolver=socket.getaddrinfo) -> str:
    """The address to connect to: refused when the host does not resolve, or when any address it has is not public
    (a name that points one of its answers at this machine is refused whole)."""
    try:
        infos = resolver(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise Refused("the host does not resolve") from None
    addrs = [i[4][0] for i in infos]
    if not addrs:
        raise Refused("the host does not resolve")
    if not all(public(a) for a in addrs):
        raise Refused("the host resolves to a local or private address")
    return addrs[0]


class _PinnedHTTP(http.client.HTTPConnection):
    def __init__(self, host: str, ip: str, port: int, timeout: float) -> None:
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self) -> None:
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


class _PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host: str, ip: str, port: int, timeout: float) -> None:
        super().__init__(host, port, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self) -> None:                               # the checked address, the host's name for TLS
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def connection(scheme: str, host: str, ip: str, port: int, timeout: float):
    return (_PinnedHTTPS if scheme == "https" else _PinnedHTTP)(host, ip, port, timeout)


def _get(sp, ua: str, timeout: float, resolver, connect, accept: str):
    port = sp.port or (443 if sp.scheme == "https" else 80)
    ip = resolve(sp.hostname, port, resolver)
    conn = connect(sp.scheme, sp.hostname, ip, port, timeout)
    path = urllib.parse.urlunsplit(("", "", sp.path or "/", sp.query, ""))
    conn.request("GET", path, headers={"User-Agent": ua, "Accept": accept})
    return conn, conn.getresponse()


def _robots_allow(sp, ua: str, timeout: float, resolver, connect) -> bool:
    try:
        conn, r = _get(sp._replace(path="/robots.txt", query=""), ua, timeout, resolver, connect, "text/plain")
        body = r.read(300_000) if r.status == 200 else b""
        conn.close()
    except Refused:
        raise
    except Exception:                                        # noqa: BLE001 -- no robots.txt to read: allowed
        return True
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.decode("utf-8", "replace").splitlines())
    return rp.can_fetch(ua, urllib.parse.urlunsplit(sp))


def fetch(url: str, *a, **k) -> dict:
    """``_fetch`` as the ``web`` lookup (order 0140, ``CB_CLIENT_MODE=1``: refused unless the firm turned it on,
    screened, logged; a refusal is this module's ``Refused``). Off: ``_fetch``."""
    from cubby_serve import client_mode
    if not client_mode.on():
        return _fetch(url, *a, **k)
    from cubby_serve import egress
    try:
        with client_mode.lookup("web", url):
            return _fetch(url, *a, **k)
    except egress.Refused as e:
        raise Refused(e.why) from None


def _fetch(url: str, ua: str | None = None, timeout: float = 10, max_bytes: int | None = None,
          deny: set[str] | None = None,
          robots: bool = True, resolver=socket.getaddrinfo, connect=connection) -> dict:
    """``{"url", "final_url", "content_type", "body", "sha256", "hops"}`` for the one page ``url`` names, or
    ``Refused``. ``resolver`` / ``connect``: the lookup and the connection (a test hands in fakes)."""
    from cubbyllm.sources.web_search import MAX_PAGE_BYTES, UA
    ua, cap, at = ua or UA, int(max_bytes or MAX_PAGE_BYTES), url
    for hop in range(MAX_REDIRECTS + 1):
        sp = check(at, deny)
        if robots and not _robots_allow(sp, ua, timeout, resolver, connect):
            raise Refused("the site's robots.txt does not allow it")
        try:
            conn, r = _get(sp, ua, timeout, resolver, connect, "text/html, text/plain")
        except Refused:
            raise
        except Exception as e:                               # noqa: BLE001 -- a page that does not load is said so
            raise Refused(f"the page did not load ({type(e).__name__})") from None
        try:
            if r.status in (301, 302, 303, 307, 308):
                loc = r.getheader("Location")
                if not loc:
                    raise Refused("a redirect with no target")
                at = urllib.parse.urljoin(at, loc)
                continue
            if r.status != 200:
                raise Refused(f"the page answered {r.status}")
            ctype = r.getheader("Content-Type") or ""
            if ctype.split(";")[0].strip().lower() not in TYPES:
                raise Refused("not a text or HTML page")
            size = r.getheader("Content-Length")
            if size and size.isdigit() and int(size) > cap:
                raise Refused("the page is too large")
            try:
                body = r.read(cap + 1)
            except Exception as e:                           # noqa: BLE001 -- cut off mid-page (IncompleteRead, a
                raise Refused(f"the page did not load ({type(e).__name__})") from None   # reset, a timeout): said so
            if len(body) > cap:
                raise Refused("the page is too large")
            return {"url": url, "final_url": at, "content_type": ctype, "body": body,
                    "sha256": hashlib.sha256(body).hexdigest(), "hops": hop}
        finally:
            conn.close()
    raise Refused("too many redirects")
