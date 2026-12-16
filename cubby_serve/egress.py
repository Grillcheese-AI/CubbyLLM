"""cubby_serve/egress.py -- nothing out of the building (order 0140, step 2; loaded only with ``CB_CLIENT_MODE=1``).

The guard sits at the socket: ``socket.socket.connect``, ``connect_ex`` and ``sendto``, ``socket.create_connection``,
the resolver (``getaddrinfo``, ``gethostbyname``, ``gethostbyname_ex``, ``gethostbyaddr``) and, on Windows, asyncio's
proactor connect. So every HTTP client Python has (urllib, http.client, and any that opens a socket) goes through it.
It allows:
  - loopback (127.0.0.0/8, ::1, ``localhost``) and local sockets (AF_UNIX);
  - the firm's own network: ``CB_CLIENT_ALLOW``, hosts, addresses or CIDRs, comma-separated (a host's addresses are
    allowed once it resolves);
  - a lookup the firm turned on, while its call runs (``allowing``; ``cubby_serve.client_mode`` opens it): its hosts, or
    any host for the web, and only on the thread making the call.
Everything else is refused before a packet leaves: ``Refused`` (a ConnectionRefusedError, so a caller's own error path
takes it as the network down), counted, and a ledger row each (kind ``egress``, verdict ``refused``). A name is never
resolved unless allowed: a DNS query is itself a packet out.

``stats()``: connections refused, connections out (allowed, not loopback) and loopback ones, since ``install``.

Not covered: another process (the VM, a subprocess) and a C library's own sockets; the box's firewall is the box's
order (0140, out of scope).

Wired: WIRED (``cubby_serve.client_mode.boot``).
"""
from __future__ import annotations

import contextlib
import errno
import ipaddress
import itertools
import os
import socket
import threading

__wiring__ = "WIRED"

ALLOW_ENV = "CB_CLIENT_ALLOW"
LOCAL_NAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}
_orig: dict = {}
_lock = threading.Lock()
_seq = itertools.count(1)
_local = threading.local()                                  # .lookup, .hosts (None: any), .ips while a lookup runs
S = {"nets": [], "hosts": set(), "ips": set(), "ledger": None, "refused": 0, "out": 0, "loopback": 0, "refusals": [],
     "out_to": {},                                           # "<lookup or firm>:<address>" -> connections let out
     "pending": []}


class Refused(ConnectionRefusedError):
    def __init__(self, host, port=None, why: str = "client mode: nothing leaves the building"):
        super().__init__(errno.ECONNREFUSED, f"egress refused: {host}:{port} ({why})")
        self.host, self.port, self.why = host, port, why


def parse_allow(spec: str | None) -> tuple[list, set]:
    nets, hosts = [], set()
    for item in (spec or "").split(","):
        item = item.strip().lower()
        if not item:
            continue
        try:
            nets.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            hosts.add(item.rstrip("."))
    return nets, hosts


def _ip(host: str):
    try:
        return ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        return None


def _local_host(h: str) -> bool:
    ip = _ip(h)
    return h in LOCAL_NAMES or (ip is not None and ip.is_loopback)


def permitted(host) -> bool:
    """May this process reach ``host`` (a name or an address) now?"""
    if host is None:
        return True                                          # getaddrinfo(None, port): this machine
    h = str(host).lower().rstrip(".")
    if not h or _local_host(h):
        return True
    ip = _ip(h)
    if ip is not None and (any(ip in n for n in S["nets"]) or str(ip) in S["ips"]):
        return True
    if ip is None and (h in S["hosts"] or any(x.startswith(".") and h.endswith(x) for x in S["hosts"])):
        return True
    if getattr(_local, "lookup", None) is not None:          # inside a lookup the firm turned on
        hosts = _local.hosts
        return hosts is None or h in hosts or h in _local.ips
    return False


def log(kind: str, fn: str, what, ok: bool, verdict: str) -> None:
    """One ledger row (kind ``egress`` or ``lookup``); held until the harness's ledger is attached (boot)."""
    import json
    with _lock:
        n = next(_seq)
    row = (f"{kind}:{n}", kind, fn, json.dumps(what, sort_keys=True, default=str), ok, verdict)
    led = S["ledger"]
    if led is None:
        with _lock:
            S["pending"].append(row)
        return
    _write(led, row)


def _write(led, row) -> None:
    name, kind, fn, what, ok, verdict = row
    try:
        led.record(f"{name}|{what}", name=name, kind=kind, fn=fn, input=what, expected=None, got=None, ok=ok,
                   verdict=verdict)
    except Exception as e:                                   # a row that cannot be written does not open the door
        print(f"  egress: not ledgered: {type(e).__name__}: {e}", flush=True)


def attach(ledger) -> None:
    """The ledger rows go to from now on (the harness's); the rows held since ``install`` are written first."""
    S["ledger"] = ledger
    if ledger is None:
        return
    with _lock:
        held, S["pending"] = S["pending"], []
    for row in held:
        _write(ledger, row)


def refuse(host, port, why: str | None = None):
    """Count, log and raise ``Refused``."""
    with _lock:
        S["refused"] += 1
        S["refusals"].append({"host": str(host), "port": port})
        del S["refusals"][:-100]
    log("egress", "refused", {"host": str(host), "port": port, "why": why or "nothing leaves the building"}, False, "refused")
    raise Refused(host, port, why or "client mode: nothing leaves the building")


_refuse = refuse


def _check(address, family=None, count: bool = True) -> None:
    if family is not None and family == getattr(socket, "AF_UNIX", object()):
        return
    if not (isinstance(address, tuple) and address):
        return                                               # a local path
    host, port = address[0], (address[1] if len(address) > 1 else None)
    if not permitted(host):
        _refuse(host, port)
    if not count:
        return
    local = _local_host(str(host).lower())
    with _lock:
        S["loopback" if local else "out"] += 1
        if not local:
            k = f"{getattr(_local, 'lookup', None) or 'firm'}:{host}"
            S["out_to"][k] = S["out_to"].get(k, 0) + 1


def _resolved(host, infos) -> None:
    """A name allowed and resolved: its addresses are allowed (for the lookup's thread, or for the firm's hosts)."""
    ips = {i[4][0] for i in infos if i and len(i) > 4 and i[4]}
    if getattr(_local, "lookup", None) is not None:
        _local.ips |= ips
    elif host is not None and not _local_host(str(host).lower()):
        S["ips"].update(ips)


def _connect(self, address):
    _check(address, self.family)
    return _orig["connect"](self, address)


def _connect_ex(self, address):
    try:
        _check(address, self.family)
    except Refused:
        return errno.ECONNREFUSED
    return _orig["connect_ex"](self, address)


def _sendto(self, data, *args):
    _check(args[-1] if args else None, self.family)
    return _orig["sendto"](self, data, *args)


def _create_connection(address, *a, **k):
    _check(address, count=False)                             # counted at the socket's connect
    return _orig["create_connection"](address, *a, **k)


def _getaddrinfo(host, *a, **k):
    if not permitted(host):
        _refuse(host, a[0] if a else None, "a name is not resolved: a DNS query leaves the building")
    infos = _orig["getaddrinfo"](host, *a, **k)
    _resolved(host, infos)
    return infos


def _by_name(key):
    def f(name, *a):
        if not permitted(name):
            _refuse(name, None, "a name is not resolved: a DNS query leaves the building")
        return _orig[key](name, *a)
    return f


def install(ledger=None, allow: str | None = None) -> None:
    """Install the guard (idempotent); ``allow`` (default ``$CB_CLIENT_ALLOW``) is the firm's own network."""
    S["nets"], S["hosts"] = parse_allow(os.environ.get(ALLOW_ENV, "") if allow is None else allow)
    if ledger is not None:
        attach(ledger)
    if _orig:
        return
    _orig.update(connect=socket.socket.connect, connect_ex=socket.socket.connect_ex, sendto=socket.socket.sendto,
                 create_connection=socket.create_connection, getaddrinfo=socket.getaddrinfo,
                 gethostbyname=socket.gethostbyname, gethostbyname_ex=socket.gethostbyname_ex,
                 gethostbyaddr=socket.gethostbyaddr)
    socket.socket.connect, socket.socket.connect_ex, socket.socket.sendto = _connect, _connect_ex, _sendto
    socket.create_connection, socket.getaddrinfo = _create_connection, _getaddrinfo
    for key in ("gethostbyname", "gethostbyname_ex", "gethostbyaddr"):
        setattr(socket, key, _by_name(key))
    try:                                                     # Windows: asyncio's proactor connects without socket.connect
        from asyncio import windows_events as we
        _orig["proactor"] = we.IocpProactor.connect
        we.IocpProactor.connect = lambda self, conn, address: (_check(address, conn.family),
                                                               _orig["proactor"](self, conn, address))[1]
    except (ImportError, AttributeError):
        pass


def uninstall() -> None:
    """Put the socket module back (tests)."""
    if not _orig:
        return
    socket.socket.connect, socket.socket.connect_ex = _orig["connect"], _orig["connect_ex"]
    socket.socket.sendto, socket.create_connection = _orig["sendto"], _orig["create_connection"]
    for key in ("getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr"):
        setattr(socket, key, _orig[key])
    if "proactor" in _orig:
        from asyncio import windows_events as we
        we.IocpProactor.connect = _orig["proactor"]
    _orig.clear()
    S.update(nets=[], hosts=set(), ips=set(), ledger=None, refused=0, out=0, loopback=0, refusals=[], pending=[], out_to={})


def installed() -> bool:
    return bool(_orig)


@contextlib.contextmanager
def allowing(name: str, hosts=None):
    """While a lookup the firm turned on runs, on this thread: its ``hosts`` (None: any host, the web's pages)."""
    prev = (getattr(_local, "lookup", None), getattr(_local, "hosts", None), getattr(_local, "ips", set()))
    _local.lookup, _local.hosts, _local.ips = name, (None if hosts is None else {h.lower() for h in hosts}), set()
    try:
        yield
    finally:
        _local.lookup, _local.hosts, _local.ips = prev


def stats() -> dict:
    with _lock:
        return {"refused": S["refused"], "out": S["out"], "loopback": S["loopback"], "out_to": dict(S["out_to"]),
                "last_refused": list(S["refusals"][-10:])}
