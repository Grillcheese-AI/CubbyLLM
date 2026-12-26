"""world_leak_works_0144 -- the world-leak set's candidates (order 0144, item 5; `world_leak_0144` step 1 to 4):
works matched to Wikidata, their fictional characters with no English or French page, the kin, residence and
birthplace facts on them, kept when the work's own text names the subject and the value within ``WINDOW``
characters.

- **A work's item:** the store's ``name`` hits on the catalog title's forms (`titles`: its first part, to a ``;`` or
  ``:``, then without a volume or "Complete", then without a leading article), the first whose author (P50, else
  P170) has a label, English or French, holding one of the catalog authors' surnames (folded).
- **A character:** ``who P1441 <work>``, and the work's own P674 (characters), kept when it is fictional (``--items``, `entity_worlds_0144`'s file: P31
  under "fictional entity"). One with an English or French page stays: the screen reads Wikipedia, and its facts
  leave when the page names them together.
- **Names:** every label and alias (3 characters or more) in English, French and ``mul`` of the subject and the
  value: the work's text is searched with all of them (a French novel's characters often have only English
  labels), and so is every reality text.

Wired: STANDALONE (`world_leak_0144 candidates` calls it).
"""
from __future__ import annotations

import collections
import json
import os
import re
import unicodedata

__wiring__ = "STANDALONE"


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()


def works(ds: str, cat: dict) -> list[dict]:
    """The inventory's creative Gutenberg texts in English or French (`creative_inventory_0144`), once each."""
    import creative_inventory_0144 as CI
    seen, out = set(), []
    for rel, creative in CI.FOLDERS:
        root = os.path.join(ds, *rel.split("/"))
        for f in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            if not f.endswith(".txt"):
                continue
            d = CI.describe(creative, os.path.join(root, f), cat)
            if d["id"] is None or d["id"] in seen or not d["creative"] or d["lang"] not in ("en", "fr") \
                    or d["tier"] not in ("before_1929", "pg_us_public"):
                continue
            seen.add(d["id"])
            r = cat.get(d["id"], {})
            out.append({"gid": d["id"], "path": os.path.join(root, f), "lang": d["lang"], "tier": d["tier"],
                        "title": r.get("Title", ""), "authors": r.get("Authors", "")})
    return out


VOLUME = re.compile(r"[\s,(]+[-\u2014\u2013]?\s*(?:volume|vol\.|tome|book|livre|part|partie)\s+(?:\d+|[ivxlc]+)\b.*$",
                    re.I)
COMPLETE = re.compile(r"[\s,(]+(?:the\s+)?complete\b.*$", re.I)
ARTICLE = re.compile(r"^(?:the|an?|les?|la|un|une)\s+|^l\u2019|^l'", re.I)


def titles(raw: str, comma: bool = True) -> list[str]:
    """A catalog title's forms to look up, in order: its first part (to a ``;`` or ``:``, as before), then without a
    volume or "Complete", then without a leading article (Cowork 03:43: better matching first); last, the part
    before a comma, a subtitle cut (the one pass of 04:37: tried only after the others)."""
    head = raw.split("\n")[0].split(";")[0].split(":")[0].strip()
    out = []
    for t in (head, COMPLETE.sub("", VOLUME.sub("", head))) + ((head.split(",")[0],) if comma else ()):
        for u in (t, ARTICLE.sub("", t)):
            u = u.strip(" ,.-\u2014\u2013")
            if len(u) >= 2 and u not in out:
                out.append(u)
    return out


def by_author(st, q: str, surnames: set[str], aliases: bool = False) -> bool:
    """Does ``q``'s author (P50, else P170) carry a catalog author's surname: in its English or French label, or,
    with ``aliases``, in any of its labels and aliases in English, French or ``mul`` (its other labels)."""
    by = st.items(q, 50) or st.items(q, 170)
    if not aliases:
        return any(s in fold(lab or "") for lg in ("en", "fr") for lab in st.labels(by, lg).values() for s in surnames)
    return any(s in fold(t) for a in by for ts in all_names(st.get(a)).values() for t in ts for s in surnames)


def match(st, w: dict, why: collections.Counter | None = None) -> str | None:
    """The first item a title form names whose author carries a catalog author's surname; every hit the store has
    for the form, in id order. The one pass of 04:37 is tried only where the earlier rules found nothing: a hit's
    edition-or-translation link (P629) leads to its work, then an author's other labels count. A hit that is an
    edition stands for its work under every rule (the characters hang on the work)."""
    surnames = {fold(a.split(",")[0]).strip() for a in w["authors"].split(";") if a.strip()} - {""}
    if not surnames:
        return None
    old = titles(w["title"], comma=False)
    hits = {t: [h["id"] if isinstance(h, dict) else h[0]
                for h in (st.ask({"op": "name", "text": t}) or {}).get("hits", [])[:200]] for t in titles(w["title"])}
    for rule, editions, aliases in (("label", False, False), ("translation", True, False), ("author_alias", True, True)):
        for t, qs in hits.items():
            for q in qs:
                if any(by_author(st, c, surnames, aliases) for c in [q] + (st.items(q, 629) if editions else [])):
                    if why is not None:
                        why[rule] += 1
                        why["comma_form"] += t not in old
                    return (st.items(q, 629) or [q])[0]
    return None


MAX_WINDOW, BANDS = 1000, (500, 750, 1000)        # Cowork 03:43: "up to 1,000 characters at most, never 3,000"


def band(g: int | None) -> str:
    """A gap's band for the counts: a name absent, within 500, 750 or 1,000 characters, or farther."""
    return "a_name_absent" if g is None else next((f"within_{b}" for b in BANDS if g <= b), "farther")


def characters(st, wq: str) -> tuple[list[str], set[str]]:
    """A work's characters: ``who P1441 <work>`` (present in the work), then the work's own P674 (characters) not
    among them; the second set says which came only from P674."""
    who = [c for c, *_ in (st.ask({"op": "who", "pid": 1441, "value": wq, "limit": 2000}) or {}).get("hits", [])]
    extra = [c for c in st.items(wq, 674) if c not in who]
    return who + extra, set(extra)


def _all(names: dict) -> list[str]:
    return [t for ts in names.values() for t in ts]


def annotate(cands: str, out: str, log: str | None = None, window: int = MAX_WINDOW) -> int:
    """Mark each row of a candidates file ``stated`` by `world_leak_words_0144.stated` in its work's text: no store,
    only the works' files (Cowork 04:13, applied after the rule was written)."""
    import creative_inventory_0144 as CI
    import world_leak_words_0144 as R
    from cubbyllm.local_paths import value
    cat = CI.catalog(os.path.join(value("CUBBY_WORLDS"), "_catalog", "pg_catalog.csv"))
    paths = {w["gid"]: w["path"] for w in works(value("CUBBY_DATASETS"), cat)}
    rows = [json.loads(t) for t in open(cands, encoding="utf-8") if t.strip()]
    n, texts = collections.Counter(), {}
    for r in rows:
        if r["work"] not in texts:
            texts = {r["work"]: open(paths[r["work"]], encoding="utf-8", errors="replace").read()}   # one at a time
        r["stated"] = R.stated(texts[r["work"]], _all(r["names"]["subject"]), _all(r["names"]["value"]), r["pid"],
                               window)
        n["stated" if r["stated"] else "not_stated"] += 1
    with open(out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(json.dumps(dict(n)))
    if log:
        with open(log, "w", encoding="utf-8") as f:
            json.dump({"order": "0144", "what": "the statement rule on the candidates (rows)", "window": window,
                       "margin": R.MARGIN, **n}, f, indent=1)
    return 0


def all_names(got: dict) -> dict:
    """{lang: [label and aliases]} in en, fr and mul."""
    out = collections.defaultdict(list)
    for lg, kind, t in got.get("names", []):
        if lg in ("en", "fr", "mul") and kind in (0, 1) and t not in out[lg]:
            out[lg].append(t)
    return dict(out)


def label(names: dict, lang: str) -> str | None:
    for lg in (lang, "mul", "en"):
        if names.get(lg):
            return names[lg][0]
    return None


def candidates(out: str, items_path: str | None = None, log: str | None = None, window: int | None = None) -> int:
    import numpy as np
    import core_facts_0144 as CF
    import creative_inventory_0144 as CI
    import fiction_in_reality_0144 as FR
    import world_leak_0144 as L
    import world_leak_words_0144 as R
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    window = L.WINDOW if window is None else window
    if not 0 < window <= MAX_WINDOW:
        raise SystemExit(f"--window {window}: at most {MAX_WINDOW} characters (Cowork, 2026-12-26 03:43)")
    store = value("CUBBY_WD_STORE")
    wp = np.load(os.path.join(os.path.dirname(os.path.normpath(store)), "wikidata_sitelinks",
                              "wikipedias_per_item.npy"))
    st = CF.Store(StoreClient(value("CUBBY_WDSTORE_EXE"), store).ask, wp)
    items = {t.strip() for t in open(items_path, encoding="utf-8") if t.strip()} if items_path else None
    cat = CI.catalog(os.path.join(value("CUBBY_WORLDS"), "_catalog", "pg_catalog.csv"))
    n, rows = collections.Counter(), []
    for w in works(value("CUBBY_DATASETS"), cat):
        n["works"] += 1
        wq = match(st, w, n)
        if not wq:
            continue
        n["works_matched"] += 1
        text = None
        chars, only_674 = characters(st, wq)
        for c in chars:
            got = st.get(c)
            if items is not None and c not in items:
                n["present_not_fictional"] += 1
                continue
            n["characters"] += 1
            n["characters_from_p674_only"] += c in only_674
            n["characters_with_a_page"] += FR.en_or_fr(got.get("sitelinks"))   # kept: the screen reads their pages
            sn = all_names(got)
            for s in got.get("statements", []):
                v = s.get("value")
                if s.get("pid") not in L.PIDS or not s.get("best") or not isinstance(v, dict) or "entity" not in v:
                    continue
                n["facts"] += 1
                vn = all_names(st.get(v["entity"]))
                subj, val = label(sn, w["lang"]), label(vn, w["lang"])
                if not subj or not val:
                    n["facts_unnamed"] += 1
                    continue
                text = open(w["path"], encoding="utf-8", errors="replace").read() if text is None else text
                a = L.spans(text, [t for ts in sn.values() for t in ts if len(t) >= 3])   # a name is a name: any
                b = L.spans(text, [t for ts in vn.values() for t in ts if len(t) >= 3])   # language's label
                if not L.near(a, b, window):
                    n["facts_not_in_the_work"] += 1
                    n["not_in_the_work_" + band(L.gap(a, b))] += 1      # how far: the yield a window would add
                    continue
                rows.append({"id": f"leak:{c}:{s['pid']}:{v['entity']}", "work": w["gid"], "work_q": wq,
                             "lang": w["lang"], "tier": w["tier"], "subject_q": c, "subject": subj, "pid": s["pid"],
                             "value_q": v["entity"], "value": val, "names": {"subject": sn, "value": vn},
                             "gap": L.gap(a, b), "stated": R.stated(text, _all(sn), _all(vn), s["pid"], window)})
                n["stated" if rows[-1]["stated"] else "not_stated"] += 1
    with open(out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    n["candidates"] = len(rows)
    print(json.dumps(dict(n)))
    if log:
        with open(log, "w", encoding="utf-8") as f:
            json.dump({"order": "0144", "what": "the world-leak set's candidates (counts)", "window": window, **n},
                      f, indent=1)
    return 0
