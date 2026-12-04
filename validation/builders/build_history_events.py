"""build_history_events -- order 0094: the history events file merged into one record an event, its dates corrected
against Wikidata, its tradition events flagged, written beside the source with the change list and the cluster list.

    python validation/builders/build_history_events.py --src <historical_facts.jsonl> [--offline]

Beside the source (off-repo; the names are fixed, the folder is the source's):
  historical_facts.merged.jsonl     one record an event: id, title, titles, aliases, start, end, approx, range,
                                    tradition, region, actors, wikidata, test (the tests whose names it holds),
                                    copies, source ids. Never impact or categories (not facts).
  historical_facts.changes.jsonl    every event whose year changed, whose copies merged or that was flagged: the
                                    copies' values, the decision and its reason; .md beside it, to read
  historical_facts.clusters.json    the clusters (titles, why joined), the near titles not joined, the rejected
                                    Wikidata matches
  _wikidata_cache_0094.json         every Wikidata response (a re-run asks nothing; --offline asks never)
Writes validation/logs/build_history_events_<date>.json (counts; no paths).

Wired: STANDALONE (order 0094; the merged file is what ``cubbyllm.worlds.events_world`` loads).
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation" / "builders")]
import history_events_merge as M  # noqa: E402
import history_events_wikidata as W  # noqa: E402

__wiring__ = "STANDALONE"

# the reader's decisions over the rule (normalized titles; Code B's read of the cluster list, 2026-12-03)
SPLIT = [("Founding of Alexandria", "Founding of the Library of Alexandria"),
         ("Mongol Invasions", "Mongol Invasion of Europe"), ("Mongol Invasions Begin", "Mongol Invasion of Europe"),
         # Cowork's read (2026-12-04): a later phase or a wider span joined with the event's start
         ("Rise of Islam", "Rise of Islam and the Islamic Golden Age"),
         ("Rise of Islam and Prophet Muhammad's Ministry", "Rise of Islam and the Islamic Golden Age"),
         ("Invention of Photography", "Invention of the Daguerreotype (Photography)"),       # 1826 against 1839
         ("Rise of Islam", "Life of Muhammad and Rise of Islam")]                            # 610 against 570
JOIN = [("Invention of Cuneiform", "Invention of Cuneiform Writing"),     # clusters joined after the rule
        # Cowork's read (2026-12-04), each only where the copies' years agree (the source's, checked)
        ("Founding of Athenian Democracy", "Athenian Democracy Established"),                      # -508
        ("Founding of the Roman Republic", "Roman Republic Established"),                          # -509
        ("World Wide Web Public Release", "World Wide Web Released to Public"),                    # 1991
        ("Galileo's Astronomical Discoveries", "Galileo's Astronomical Observations"),             # 1609-1610
        ("Qin Dynasty Unification of China", "Unification of China by Qin Shi Huang"),             # -221
        ("End of Apartheid in South Africa", "Abolition of Apartheid in South Africa"),            # 1990-1994
        ("End of Apartheid in South Africa", "Dismantling of Apartheid in South Africa")]          # 1990-1994
END_FIRST = ("end of", "fall of", "completion of", "collapse of", "dissolution of", "death of")   # "The Black Death"
END_LAST = {"ends", "ended", "completed", "completes", "completion", "falls", "collapses", "dies"}   # is not an end


def held_names(gen3: pathlib.Path | None) -> set[str]:
    """The gen-3 held split's seeds (a test set), folded."""
    out: set[str] = set()
    if gen3 and gen3.exists():
        for line in gen3.open(encoding="utf-8"):
            r = json.loads(line)
            if r.get("split") == "held":
                out |= {W.fold(s) for s in re.findall(r'SEED, "([^"]+)"', r.get("program") or "")}
    return out


def e6_held(name: str) -> bool:
    """E6's held split (build_ground_sft.split_of): one name in ten, by its hash."""
    k = " ".join(re.sub(r"[^\w\s]", " ", str(name).lower()).split())
    return int(hashlib.sha256(k.encode()).hexdigest(), 16) % 10 == 0


def plausible(m: dict | None, starts: list[int]) -> bool:
    """A match one of whose dates lies within the copies' tolerance (a wrong item dates another thing)."""
    if m is None:
        return False
    return any(min(abs(d["year"] - s) for s in starts) <= M.tolerance(min(starts + [d["year"]])) + d["span"]
               for d in m["starts"])


def joined(cs: list[dict], join) -> list[dict]:
    """The reader's joins over the rule: the clusters holding each pair's titles become one."""
    for a, b in join:
        ia = next((i for i, c in enumerate(cs) if any(M.norm_title(t) == M.norm_title(a) for t in c["titles"])), None)
        ib = next((i for i, c in enumerate(cs) if any(M.norm_title(t) == M.norm_title(b) for t in c["titles"])), None)
        if ia is None or ib is None or ia == ib:
            continue
        lo, hi = sorted((ia, ib))
        cs[lo] = {"rows": cs[lo]["rows"] + cs[hi]["rows"], "titles": cs[lo]["titles"] + cs[hi]["titles"],
                  "why": cs[lo]["why"] + [f"{a!r} ~ {b!r}: the reader's join"] + cs[hi]["why"]}
        del cs[hi]
    return cs


def record(i: int, c: dict, m: dict | None, gen3: set[str]) -> tuple[dict, dict]:
    rows = c["rows"]
    title = M.canonical(c["titles"], rows)
    trad = M.tradition([r.get("text", "") for r in rows], c["titles"])
    k = M.norm_title(title)                               # "Completion of ...": a period's copy gives its end
    at_end = k.startswith(END_FIRST) or k.split()[-1] in END_LAST
    starts = [r["year_end"] if at_end and r.get("year_end") is not None else r["year_start"] for r in rows]
    zero = 0 in starts                                    # no year 0: a copy that writes it means about AD 1
    starts = [1 if y == 0 else y for y in starts]
    ok = plausible(m, starts) and not trad                # a legend's item dates the story, not its tradition
    s = M.decide(starts, {"dates": m["starts"], "whole": m["whole"]} if ok else None)
    s = {**s, "approx": s["approx"] or zero}
    ends = [None] * len(rows) if at_end else [r.get("year_end") for r in rows]
    e = M.decide(ends, {"dates": m["ends"], "whole": True} if ok and m["ends"] else None)
    if e["year"] is not None and s["year"] is not None and e["year"] < s["year"]:
        e = {"year": None, "approx": False, "range": None, "how": "dropped: before the start"}
    region, actors = M.union(rows)
    aliases = [t for t in dict.fromkeys(W.clean(t) for t in c["titles"]) if M.norm_title(t) != M.norm_title(title)]
    if ok and m["whole"] and m["label"] and W.fold(m["label"]) not in {W.fold(a) for a in aliases + [title]}:
        aliases.append(m["label"])
    names = [title] + aliases
    test = (["gen3"] if any(W.fold(n) in gen3 for n in names) else []) + (["e6"] if any(e6_held(n) for n in names) else [])
    rec = {"id": f"ev_{i:04d}", "title": title, "aliases": aliases, "start": s["year"], "end": e["year"],
           "approx": bool(s["approx"]), "range": s["range"], "tradition": bool(trad), "region": region,
           "actors": actors, "wikidata": m["qid"] if ok else None, "test": test, "copies": len(rows),
           "source_ids": [r["id"] for r in rows]}
    change = {"id": rec["id"], "title": title, "titles": c["titles"], "copies": len(rows),
              "start_values": dict(collections.Counter(starts)), "start": s,
              "end_values": dict(collections.Counter(str(r.get("year_end")) for r in rows)), "end": e,
              "wikidata": ({k: m[k] for k in ("qid", "label", "term", "whole", "starts", "ends", "description")}
                           if m else None),
              "wikidata_used": ok, "tradition": trad, "joined": c["why"], "at_end": at_end, "year_zero": zero}
    return rec, change


def contradicted(rec: dict, m: dict | None) -> bool:
    """The acceptance's check: a start year outside every date of the event's own matched item (beyond the item's
    precision), and not kept as a stated range."""
    if not rec["wikidata"] or not m or not m["whole"] or rec["start"] is None or rec["range"]:
        return False
    return not any(d["year"] - d["span"] <= rec["start"] <= d["year"] + d["span"] for d in m["starts"])


def changed(ch: dict) -> list[str]:
    """Why an event is on the change list (empty: not on it)."""
    out = []
    if len(ch["titles"]) > 1:
        out.append("merged")
    if len(ch["start_values"]) > 1 or ch["start"]["how"] in ("wikidata", "range"):
        out.append(f"start {ch['start']['how']}")
    if ch["start"]["approx"]:
        out.append("approx")
    if len({k for k in ch["end_values"] if k != "None"}) > 1 or ch["end"]["how"].startswith(("wikidata", "dropped")):
        out.append(f"end {ch['end']['how']}")
    if ch["tradition"]:
        out.append("tradition")
    return out


def md(changes: list[dict]) -> str:
    lines = ["# historical_facts: the change list (order 0094)", "",
             "| id | title | copies | start values | start | end values | end | why | wikidata |", "|" + "---|" * 9]
    for ch in changes:
        sv = ", ".join(f"{k}x{v}" if v > 1 else str(k) for k, v in ch["start_values"].items())
        ev = ", ".join(f"{k}x{v}" if v > 1 else str(k) for k, v in ch["end_values"].items())
        wd = (f"{ch['wikidata']['qid']} {'/'.join(str(d['year']) for d in ch['wikidata']['starts'])}"
              f"{'' if ch['wikidata']['whole'] else ' (its object)'}") if ch["wikidata"] else ""
        lines.append(f"| {ch['id']} | {ch['title']} | {ch['copies']} | {sv} | {ch['start']['year']} "
                     f"({ch['start']['how']}) | {ev} | {ch['end']['year']} | {'; '.join(ch['why'])}"
                     f"{' -- ' + ch['tradition'] if ch['tradition'] else ''} | {wd}{'' if ch['wikidata_used'] else ' (not used)' if wd else ''} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--gen3", default=None, help="the gen-3 free-text file (its held split's seeds are listed)")
    ap.add_argument("--offline", action="store_true", help="the cache only: no Wikidata call")
    a = ap.parse_args()
    src = pathlib.Path(a.src)
    rows = [json.loads(line, strict=False) for line in src.open(encoding="utf-8") if line.strip()]
    cs = M.clusters(rows, JOIN, SPLIT)
    print(f"{len(rows)} rows, {len(cs)} clusters before Wikidata", flush=True)
    if a.offline:
        def fetch(_url):
            raise RuntimeError("offline")
    else:
        from cubby_serve.sources.http import wikidata
        fetch = wikidata()
    wd = W.Wikidata(fetch, src.with_name("_wikidata_cache_0094.json"))
    found = W.lookup(wd, [c["titles"] for c in cs])
    cs, found = M.join_by_item(cs, found, SPLIT)
    n_before = len(cs)
    cs = joined(cs, JOIN)
    if len(cs) != n_before:                               # a reader's join: its Wikidata match looked up again
        found = W.lookup(wd, [c["titles"] for c in cs], log=lambda _m: None)
    if a.gen3 is None:
        from cubbyllm.local_paths import data_dir
        a.gen3 = str(data_dir("gen3_free_text.jsonl"))
    gen3 = held_names(pathlib.Path(a.gen3))
    recs, changes = [], []
    for i, (c, m) in enumerate(zip(cs, found)):
        rec, ch = record(i, c, m, gen3)
        recs.append(rec)
        ch["why"] = changed(ch)
        if ch["why"]:
            changes.append(ch)
    with src.with_name("historical_facts.merged.jsonl").open("w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
    with src.with_name("historical_facts.changes.jsonl").open("w", encoding="utf-8") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in changes)
    src.with_name("historical_facts.changes.md").write_text(md(changes), encoding="utf-8")
    rejected = [{"title": c["titles"][0], "copies": sorted({r["year_start"] for r in c["rows"]}), "item": m["qid"],
                 "label": m["label"], "year": m["start"]["year"]} for c, m in zip(cs, found)
                if m and not plausible(m, [r["year_start"] for r in c["rows"]])]
    src.with_name("historical_facts.clusters.json").write_text(json.dumps(
        {"clusters": [{"id": r["id"], "titles": c["titles"], "why": c["why"]} for r, c in zip(recs, cs) if len(c["titles"]) > 1],
         "near_titles_not_joined": M.near_misses(cs), "wikidata_matches_rejected": rejected}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    how = collections.Counter(ch["start"]["how"] for ch in changes)
    counts = {"rows": len(rows), "events": len(recs), "merged": sum(len(c["titles"]) > 1 for c in cs),
              "wikidata_matched": sum(bool(r["wikidata"]) for r in recs), "wikidata_rejected": len(rejected),
              "changed": len(changes), "start_decided": dict(how), "approx": sum(r["approx"] for r in recs),
              "tradition": sum(r["tradition"] for r in recs), "test_names": sum(bool(r["test"]) for r in recs),
              "wikidata_calls": wd.calls, "wikidata_failed": wd.failed, "date": _dt.date.today().isoformat(),
              "contradicted_by_its_item": [r["id"] for r, m in zip(recs, found) if contradicted(r, m)]}
    out = ROOT / "validation" / "logs" / f"build_history_events_{counts['date']}.json"
    out.write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=1), "\n->", out.name, flush=True)


if __name__ == "__main__":
    main()
