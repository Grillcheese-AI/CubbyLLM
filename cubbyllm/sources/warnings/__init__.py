"""cubbyllm/sources/warnings -- official warnings and travel advice, kept as their issuers publish them (order 0025).

Each issuer's file is read into statements (``statement``); the store keeps each version and each change the issuer
published (``store``); the poll runs inside the news collector's run, only when ``CUBBY_WARNINGS_ARCHIVE`` names a
folder (``poll``). What fetches is the server's: this package is handed the collector's polite fetch and opens no
socket.

Wired: WIRED (``cubbyllm.sources.news.archive.Archive.poll_all``, when its key is set).
"""
__wiring__ = "WIRED"
