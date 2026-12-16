"""validation/cascades_causes_0134.py -- order 0134, step 4 (items 12 and the question): the causes the fetched pages
state, counted per link, and H-P9's second part read on step 1b's links.

    python validation/cascades_causes_0134.py [--source pool|export|mentions|coverage|coverage_archive]
        [--store <step 1's events.sqlite>] [--seed 0]

Offline. The reports: ``export``, the export rows' own URLs (``cascades_pages_0134.py`` picked, ``.._read.py``
fetched: ``pages_pick.jsonl``, ``pages_read.jsonl``, ``pages/``); ``mentions``, two mentions of each B event from
different sites (``cascades_mentions_0134.py``: ``mentions_pick.jsonl``, ``mentions_read.jsonl``, ``pages_m/``);
``pool`` (the default; Cowork, 2026-12-16, 06:03: the mentions, with the export-row read joining the pool), both. A
report is its URL: one URL counts once in an episode, and a page fetched by either read is read from where it is.

- **Sentences:** a page's text by 0093's parser (``parse_page``); only its lines of at least ``MIN_WORDS`` words (the
  article's paragraphs, not its menus and other headlines), split into sentences. Each is read by ``causes.read``
  (the order's cue list; no model reads a sentence).
- **Each link's count** (item 12), over its reports that were read (M): N state A's kind as the cause of B's kind (B
  is root 19, fight), K state another cause of B's kind, the rest none; a party's claim counts, and is said as a claim.
  The sites and B's dates beside.
- **The question:** of the links that pass 1b's gate (root 19's), those whose reports state A as B's cause in at least
  3 reports from at least 2 sites, against the rest: pooled Brier skill on 2026 (step 1b's firings, both base
  rates), each group at least 20 links; else it is not readable on 1b, said with the two sizes. Also the share of
  links whose reports state another cause more often than A.
- **Beside, not a line:** how many read pages name a fight at all (root 19's words in the kinds' list), and the counts
  over those pages alone; and, wider, how many name any violence (roots 18 to 20: attack, fight, mass violence).
- **The 100 causes for Nick** (seed 0) go beside the store (``causes_100_<source>.md``), with their sentences, sites
  and dates:
  sentences from news sites stay out of the public repo; the log keeps the counts.

No look-ahead: every report was picked from GDELT rows reported before 2026 (``cascades_pages_0134.py``; a page
fetched today may have been edited since, which the record cannot see).
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import pathlib
import re
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import causes, fresh  # noqa: E402
from cubbyllm.cascades.kinds import WEB_WORDS  # noqa: E402
from cubbyllm.cascades.link import Link  # noqa: E402
from cubbyllm.cascades.places import fold  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

B = "19"
MIN_WORDS = 8
MIN_REPORTS, MIN_SITES, MIN_LINKS, LINE = 3, 2, 20, 0.02
FIGHT = {fold(w.replace("-", " ")) for c, ws in WEB_WORDS if c == B for w in ws.split()}
VIOLENCE = {fold(w.replace("-", " ")) for c, ws in WEB_WORDS if c in ("18", "19", "20") for w in ws.split()}
_TOKEN = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"“«'A-ZÀ-Ý])")


def sentences(text: str) -> list[str]:
    """The sentences of a page's paragraph lines (at least ``MIN_WORDS`` words)."""
    return [s for line in text.split("\n") if len(line.split()) >= MIN_WORDS for s in _SPLIT.split(line) if s.strip()]


def names_fight(sents: list[str], words: set[str] = FIGHT) -> bool:
    """Does a sentence hold one of ``words`` (root 19's by default; ``VIOLENCE``: roots 18 to 20)?"""
    for s in sents:
        toks = [fold(t.replace("-", " ")) for t in _TOKEN.findall(s)]
        if words & (set(toks) | {f"{a} {b}" for a, b in zip(toks, toks[1:])}):
            return True
    return False


def verdict(found: list, a_kind: str) -> str:
    """'a' (A's kind stated as B's cause), 'other' (another cause of B's kind) or 'none'."""
    of_b = [c for c in found if c.effect == B]
    return "a" if any(c.cause == a_kind for c in of_b) else "other" if of_b else "none"


def counts(link_reports: dict, found: dict, reads: dict, a_kind: dict, keep=lambda g: True, key: str = "key") -> dict:
    out = {}
    for lid, reps in link_reports.items():
        rd = [p for p in reps if reads.get(p[key], {}).get("page") == "read" and keep(p[key])]
        v = [(p, verdict(found[p[key]], a_kind[lid])) for p in rd]
        n_a = [p for p, x in v if x == "a"]
        out[lid] = {"m": len(rd), "n": len(n_a), "k": sum(x == "other" for _, x in v),
                    "none": sum(x == "none" for _, x in v),
                    "claims": sum(1 for p in n_a if any(c.claimant for c in found[p[key]] if c.effect == B)),
                    "sites_n": sorted({p["site"] for p in n_a}), "days_n": sorted(p["b_day"] for p in n_a)}
    return out


def question(per_link: dict, firings: dict) -> dict:
    named = sorted(l for l, c in per_link.items() if c["n"] >= MIN_REPORTS and len(c["sites_n"]) >= MIN_SITES)
    rest = sorted(set(per_link) - set(named))
    pooled = lambda ids: fresh.summary([tuple(f) for l in ids for f in firings.get(l, [])])
    out = {"named": len(named), "rest": len(rest), "named_ids": named,
           "another_more_than_a": sum(1 for c in per_link.values() if c["k"] > c["n"]),
           "with_a_report_read": sum(1 for c in per_link.values() if c["m"])}
    if len(named) < MIN_LINKS or len(rest) < MIN_LINKS:
        out["readable"] = f"no: {len(named)} and {len(rest)} links, each group needs at least {MIN_LINKS}"
        return out
    g, r = pooled(named), pooled(rest)
    keep = ("n", "hits", "skill", "skill_burst")
    out.update(readable="yes", named_pooled={k: g[k] for k in keep}, rest_pooled={k: r[k] for k in keep})
    if None not in (g["skill"], r["skill"], g["skill_burst"], r["skill_burst"]):
        d, db = g["skill"] - r["skill"], g["skill_burst"] - r["skill_burst"]
        out.update(difference=round(d, 4), difference_burst=round(db, 4),
                   past_line=bool(d >= LINE and db >= LINE))
    return out


def pooled(folder: pathlib.Path, source: str) -> tuple[list[dict], dict]:
    """(the picked reports, each with its URL's ``key``, one a URL an episode;
    {key: read record with its page's path})."""
    from cascades_mentions_0134 import key_of
    load = lambda name: [json.loads(x) for x in (folder / name).read_text(encoding="utf-8").splitlines() if x] \
        if (folder / name).exists() else []
    reads, gid_key = {}, {}
    for r in load("pages_read.jsonl"):
        k = gid_key[r["gid"]] = key_of(r["url"]) if r.get("url") else f"gid:{r['gid']}"
        if reads.get(k, {}).get("page") != "read":
            reads[k] = dict(r, path=folder / "pages" / f"{r['gid']}.html.gz")
    for name, sub in (("mentions_read.jsonl", "pages_m"), ("coverage_read.jsonl", "pages_c"),
                      ("archive_read.jsonl", "pages_a")):               # archived pages carry ``archived``
        for r in load(name):
            if reads.get(r["key"], {}).get("page") != "read":
                reads[r["key"]] = dict(r, path=folder / sub / f"{r['key']}.html.gz")
    if source in ("coverage", "coverage_archive"):   # item 11 widened: every episode, its B happening's pages until 2
        done = {r["b"]: r["read"] for r in load("coverage_done.jsonl")}
        if source == "coverage_archive":             # with the Archive's copies, counted beside, never silently
            for r in load("archive_done.jsonl"):
                done[r["b"]] = done.get(r["b"], []) + r["archived"]
        picks = [dict(p, key=k, site=reads.get(k, {}).get("site", p["site"]))   # the page's own site
                 for p in load("pages_pick_all.jsonl") for k in done.get(p["b"], [])]
        return dedup(picks), reads
    picks = [dict(p, key=gid_key[p["gid"]]) for p in load("pages_pick.jsonl") if p["gid"] in gid_key] \
        if source in ("export", "pool") else []
    picks += load("mentions_pick.jsonl") if source in ("mentions", "pool") else []
    return dedup(picks), reads


def dedup(picks: list[dict]) -> list[dict]:
    """One report a URL an episode, in the picks' order."""
    seen, out = set(), []
    for p in picks:
        if (p["link"], p["episode"], p["key"]) not in seen:
            seen.add((p["link"], p["episode"], p["key"]))
            out.append(p)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", choices=("pool", "export", "mentions", "coverage", "coverage_archive"), default="pool")
    ap.add_argument("--store")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--log")
    a = ap.parse_args()
    from cubbyllm.sources.web_pages import parse_page
    t0 = time.time()
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    load = lambda name: [json.loads(x) for x in (folder / name).read_text(encoding="utf-8").splitlines() if x]
    picks, reads = pooled(folder, a.source)
    a_kind = {l["id"]: l["a"]["kinds"][0].split(":")[1] for l in load("links_learned_1b.jsonl")
              if l["b"]["kinds"] == [f"cameo:{B}"]}
    firings = {x["id"]: x["firings"] for x in load("firings_1b.jsonl") if x["id"] in a_kind}
    link_reports = collections.defaultdict(list)
    for p in picks:
        link_reports[p["link"]].append(p)
    found, fight, violence, n_sent = {}, {}, {}, 0
    for gid in sorted({p["key"] for p in picks}):
        r = reads.get(gid, {})
        if r.get("page") != "read":
            continue
        body = gzip.decompress(r["path"].read_bytes())
        sents = sentences(parse_page(body, r.get("content_type", ""))["text"])
        n_sent += len(sents)
        found[gid] = [c for s in sents for c in causes.read(s)]
        fight[gid] = names_fight(sents)
        violence[gid] = names_fight(sents, VIOLENCE)
    per_link = counts(link_reports, found, reads, a_kind)
    fought = counts(link_reports, found, reads, a_kind, keep=lambda g: fight.get(g, False))
    every = [(g, c) for g in sorted(found) for c in found[g]]
    rng = np.random.default_rng(a.seed)
    hundred = [every[i] for i in sorted(rng.choice(len(every), min(100, len(every)), replace=False))] if every else []
    with (folder / f"causes_100_{a.source}.md").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# Order 0134, step 4: {len(hundred)} causes read from real pages ({a.source}, seed {a.seed})\n\n")
        for n, (g, c) in enumerate(hundred, 1):
            claim = f" (a claim by {c.claimant})" if c.claimant else ""
            fh.write(f"{n}. {reads[g]['site']}, B on {reads[g]['b_day']}: cause {c.cause} -> effect {c.effect}, "
                     f"\"{c.cue}\"{claim}\n   > {c.sentence}\n\n")
    total = lambda d, k: sum(c[k] for c in d.values())
    log = {"source": a.source, "reports_picked": len(picks), "urls": len({p["key"] for p in picks}),
           "pages_read": len(found), "pages_read_archived": sum(1 for g in found if reads[g].get("archived")),
           "pages_read_share": round(len(found) / max(1, len({p["key"] for p in picks})), 3),
           "sentences": n_sent, "causes": len(every),
           "causes_of_b": sum(1 for _, c in every if c.effect == B),
           "claims": sum(1 for _, c in every if c.claimant),
           "by_cue": dict(collections.Counter(c.cue for _, c in every).most_common()),
           "by_pair": dict(collections.Counter(f"{c.cause}->{c.effect}" for _, c in every).most_common(15)),
           "pages_naming_a_fight": sum(fight.values()),
           "pages_naming_a_fight_share": round(sum(fight.values()) / len(fight), 3) if fight else None,
           "pages_naming_violence_share": round(sum(violence.values()) / len(violence), 3) if violence else None,
           "reports": {k: total(per_link, k) for k in ("m", "n", "k", "none", "claims")},
           "reports_on_pages_naming_a_fight": {k: total(fought, k) for k in ("m", "n", "k", "none")},
           "question": question(per_link, firings),
           "question_on_pages_naming_a_fight": question(fought, firings),
           "listed_for_nick": len(hundred), "per_link": per_link, "wall_s": round(time.time() - t0, 1)}
    path = pathlib.Path(a.log) if a.log else stamp(f"cascades_causes_0134_{a.source}")
    path.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "per_link"}, indent=1))


if __name__ == "__main__":
    main()
