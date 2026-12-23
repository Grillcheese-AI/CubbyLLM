"""validation/builders/sitelinks_0144.py -- how many Wikipedias have an article on each Wikidata item (order 0144).

0144 ranks its main entities by that count; the hot store keeps only the enwiki and frwiki sitelinks. This streams
Wikimedia's ``wikidatawiki-<date>-wb_items_per_site.sql.gz`` (every item's sitelinks; Wikidata, CC0) and writes,
beside it, ``wikipedias_per_item.npy`` (uint16, index = the item's number: Q42 -> [42]) and ``.json`` (the source,
its date, the rows read, the sites counted). A site counts when its id is a language's Wikipedia: ``<code>wiki``,
not Commons, Wikispecies, Meta, MediaWiki, Wikidata, Wikisource's multilingual site, the Incubator, Wikimania,
Outreach, the Foundation, Wikifunctions or a test wiki.

    python validation/builders/sitelinks_0144.py <the .sql.gz> [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import datetime
import gzip
import json
import pathlib
import re
import sys
import time

__wiring__ = "STANDALONE"

NOT_WIKIPEDIA = {"commonswiki", "specieswiki", "metawiki", "mediawikiwiki", "wikidatawiki", "sourceswiki",
                 "incubatorwiki", "wikimaniawiki", "outreachwiki", "foundationwiki", "wikifunctionswiki",
                 "testwiki", "test2wiki", "testwikidatawiki", "testcommonswiki", "labswiki", "labtestwiki",
                 "strategywiki", "usabilitywiki", "votewiki", "advisorywiki", "nostalgiawiki", "tenwiki",
                 "loginwiki", "officewiki", "collabwiki", "ombudsmenwiki", "stewardwiki", "apiportalwiki",
                 "beta_wikiversity", "betawikiversity", "donatewiki", "qualitywiki", "searchcomwiki"}
ROW = re.compile(rb"\((\d+),(\d+),'([a-z0-9_-]+)',")
SITE = re.compile(r"^[a-z][a-z0-9_-]*wiki$")


def is_wikipedia(site: str) -> bool:
    return bool(SITE.match(site)) and site not in NOT_WIKIPEDIA


def count(path: str, top: int = 140_000_000, log=print) -> tuple:
    import numpy as np
    counts = np.zeros(top, dtype=np.uint16)
    sites: dict[str, int] = {}
    rows, next_log = 0, 20_000_000
    t0 = time.perf_counter()
    with gzip.open(path, "rb") as f:
        for line in f:                                     # the rows may follow "INSERT ... VALUES" on lines of
            if line.startswith((b"CREATE", b"  `", b"  PRIMARY", b"  UNIQUE", b"  KEY")):   # their own: every line
                continue
            for m in ROW.finditer(line):
                rows += 1
                site = m.group(3).decode()
                ok = sites.get(site)
                if ok is None:
                    ok = sites[site] = int(is_wikipedia(site))
                if ok:
                    q = int(m.group(2))
                    if q >= len(counts):
                        counts = np.concatenate([counts, np.zeros(q - len(counts) + 1_000_000, dtype=np.uint16)])
                    counts[q] += 1
            if rows >= next_log:
                log(f"  {rows:,} rows, {time.perf_counter() - t0:.0f} s")
                next_log += 20_000_000
    return counts, rows, sorted(s for s, ok in sites.items() if ok), sorted(s for s, ok in sites.items() if not ok)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args(argv)
    import numpy as np
    out = pathlib.Path(a.out_dir or pathlib.Path(a.dump).parent)
    counts, rows, wp, other = count(a.dump)
    last = int(np.nonzero(counts)[0].max()) + 1 if counts.any() else 0
    np.save(out / "wikipedias_per_item.npy", counts[:last])
    date = re.search(r"(\d{8})", pathlib.Path(a.dump).name)
    meta = {"source": pathlib.Path(a.dump).name, "dump_date": date.group(1) if date else None,
            "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": rows,
            "items_with_one_or_more": int((counts > 0).sum()), "wikipedias": len(wp), "not_counted": other,
            "licence": "Wikidata, CC0"}
    (out / "wikipedias_per_item.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("rows", "items_with_one_or_more", "wikipedias")}),
          "top:", [(f"Q{i}", int(counts[i])) for i in np.argsort(counts[:last])[::-1][:8]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
