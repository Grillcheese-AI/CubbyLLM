"""cubbyllm/sources/web_report.py -- order 0093's read (``CB_WEB_REPORT=1``): what the web reports about a question,
kept only where two independent sites state it. Deterministic: no model reads the pages here.

- **The search:** one a question, its query the question's content words (``query``); recent results asked for when
  the route's cue is recency. The pages: at most five, the hits' own order, through the web source's robots.txt,
  caps and cache (``page``).
- **The sentences:** from each hit's snippets and its page, those that name the question's subject: every name the
  question holds (one of its words), or, a question with no name, two of its content words.
- **A claim** is a sentence's names (capitalised runs, months, days and the subject's own words aside, and never the
  site's own name), its numbers ("1 million" = "1,000,000" = 1000000; "45%") and its dates (ISO). A sentence with
  neither a name nor a number is no claim.
- **Kept** when sites of two independent witnesses state it: a sentence of another site holds all of its names and
  numbers. Sites are registrable domains, mirrors folded, archives not witnesses (``site_of``); two sites whose
  sentences share an 8-word run (the claim's own words aside) copied one text and count once. **Held** on one: a held
  claim is never spoken. The record keeps both, with every page and the sentence each site gave.

Wired: WIRED (``cubbyllm/reasoning/web_report_answer.py`` reads through it).
"""
from __future__ import annotations

import re

from .web_frames import _SENT
from .web_pages import site_of

__wiring__ = "WIRED"

MAX_PAGES = 5
STOP = frozenset("""a an the and or but of to in on at by for with from about into over under after before as is are was
were be been being has have had do does did will would can could should may might must shall what who whom whose which
when where why how that this these those it its it's he she they them his her their there here i me my you your we
our us tell please know any some much many more most also just than then so if not no yes up out off again latest
news recent recently today tonight week month year announce announced announcement going on story happening want
wants wanted s re ve ll d""".split())
NOT_NAMES = frozenset("""monday tuesday wednesday thursday friday saturday sunday january february march april may june
july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec i""".split())
OUTLETS = frozenset("""reuters associated press ap afp bloomberg cnn bbc nbc cbs abc news fox msnbc npr guardian times
post journal axios politico verge techcrunch wired cnbc forbes""".split())
MULT = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9, "trillion": 1e12}
WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "dozen": 12, "twenty": 20, "fifty": 50, "hundred": 100}
_MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_M = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
DATES = [re.compile(rf"\b{_M} (\d{{1,2}})(?:st|nd|rd|th)?,? (\d{{4}})\b", re.I),        # November 28, 2026
         re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)? (?:of )?{_M},? (\d{{4}})\b", re.I),  # 28 November 2026
         re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")]
NUM = re.compile(r"(?<![\w.])\$?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?:\s?(%|(?:percent|per cent|thousand|"
                 r"million|billion|trillion|bn|k|m)\b))?", re.I)
WNUM = re.compile(r"\b(a|an|one|two|three|four|five|six|seven|eight|nine|ten|twenty|fifty|a hundred|hundreds of|"
                  r"thousands of)\s+(thousand|million|billion|trillion)\b", re.I)
_WORD = re.compile(r"[A-Za-zÀ-ÿ][\w'’\-&.]*")


def words(text: str) -> list[str]:
    return [w.lower().strip("'’.-").removesuffix("'s").removesuffix("’s") for w in _WORD.findall(text or "")]


def content_words(text: str) -> list[str]:
    """The question's words that are not function words, cues or question words, once each, in order."""
    out = []
    for w in words(text) + re.findall(r"\b\d[\d,.]*\b", text or ""):
        if w and w not in STOP and len(w) > 1 and w not in out:
            out.append(w)
    return out


def query(question: str) -> str:
    return " ".join(content_words(question))


def _num(v: float) -> str:
    return str(int(v)) if abs(v - round(v)) < 1e-9 else f"{v:g}"


def numbers(text: str) -> tuple[set[str], str]:
    """The sentence's dates (ISO) and numbers, canonical; and the text with them taken out (for the names)."""
    out, rest = set(), text
    for i, rx in enumerate(DATES):
        for m in rx.finditer(rest):
            if i == 2:
                out.add(m.group(0))
            else:
                mon, day = (m.group(1), m.group(2)) if i == 0 else (m.group(2), m.group(1))
                out.add(f"{m.group(3)}-{_MON[mon.lower()[:3]]:02d}-{int(day):02d}")
        rest = rx.sub(" ", rest)
    for m in WNUM.finditer(rest):
        base = {"a hundred": 100, "hundreds of": 100, "thousands of": 1000}.get(m.group(1).lower(), WORDS.get(m.group(1).lower(), 1))
        out.add(_num(base * MULT[m.group(2).lower()]))
    rest = WNUM.sub(" ", rest)
    for m in NUM.finditer(rest):
        v, unit = float(m.group(1).replace(",", "")), (m.group(2) or "").lower()
        if unit in ("%", "percent", "per cent"):
            out.add(_num(v) + "%")
        elif unit in ("m", "k") and not m.group(0).startswith("$"):
            out.add(_num(v))                                  # "5 m" is a distance more often than a million
        else:
            out.add(_num(v * MULT.get(unit, 1)))
    return out, NUM.sub(" ", rest)


def names(text: str, subject: set[str], sites: set[str] = frozenset()) -> set[str]:
    """Runs of capitalised words, folded; a run's function, month and subject words dropped, a site's name dropped."""
    out, run, first = set(), [], [True]

    def close():
        kept = [w for w in run if w not in STOP and w not in NOT_NAMES and w not in subject and w not in sites
                and w not in OUTLETS]
        if kept:
            out.add(" ".join(kept))
        run.clear()
    for tok in re.findall(r"[\w'’\-&.]+|[^\w\s]", text or ""):
        w = tok.lower().strip("'’.-").removesuffix("'s").removesuffix("’s")
        at_start, first[0] = first[0], False
        if at_start and tok[:1].isupper() and not re.search(r".[A-Z0-9]", tok):
            continue                                          # "Officials said": a sentence's capital, not a name
        if tok[:1].isupper() and w:
            run.append(w)
        elif run and w in ("of", "de", "the", "and", "&") and tok.islower():
            run.append(w)
        else:
            close()
    close()
    return {n for n in out if n.split()[-1] not in ("of", "de", "the", "and", "&")}


def site_words(site: str | None) -> set[str]:
    return {site.split(".")[0]} if site else set()


def names_subject(sentence: str, subject: dict) -> bool:
    low = set(words(sentence))
    if subject["names"]:
        return all(any(w in low for w in n.split() if len(w) > 2) for n in subject["names"])
    need = min(2, len(subject["words"]))
    return need > 0 and sum(w in low for w in subject["words"]) >= need


def subject_of(question: str) -> dict:
    """The question's names (its capitalised runs; its first word only when written like a name) and its content
    words."""
    return {"names": sorted(names(question, set())), "words": content_words(question)}


def claims_of(sentence: str, site: str, url: str, subject: dict, sites: set[str] = frozenset()) -> dict | None:
    nums, rest = numbers(sentence)
    nm = names(rest, set(subject["words"]), site_words(site) | set(sites))
    if not (nums or nm):
        return None
    return {"names": sorted(nm), "numbers": sorted(nums), "site": site, "url": url, "sentence": sentence.strip()}


def _copied(a: str, b: str, own: set[str], n: int = 8) -> bool:
    def sh(s):
        ws = [w for w in words(s) if w not in own]
        return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}
    return bool(sh(a) & sh(b))


def witnesses(claim: dict, support: list[dict]) -> list[str]:
    """The independent sites among the claim's and its supporters' (one copied text counts once)."""
    own = set(" ".join(claim["names"]).split()) | set(claim["numbers"])
    by_site: dict[str, str] = {}
    for c in [claim] + support:
        by_site.setdefault(c["site"], c["sentence"])
    groups: list[list[str]] = []
    for site, sent in by_site.items():
        g = next((g for g in groups if any(_copied(sent, by_site[o], own) for o in g)), None)
        (g.append(site) if g else groups.append([site]))
    return [g[0] for g in groups]


def tally(found: list[dict], min_sites: int = 2) -> tuple[list[dict], list[dict]]:
    """(kept, held): each claim with the sites that state all its names and numbers, and how many are independent."""
    kept, held, seen = [], [], set()
    for c in found:
        key = (tuple(c["names"]), tuple(c["numbers"]))
        if key in seen:
            continue
        seen.add(key)
        sup = [d for d in found if d["site"] != c["site"] and set(c["names"]) <= set(d["names"])
               and set(c["numbers"]) <= set(d["numbers"])]
        w = witnesses(c, sup)
        rec = dict(c, sites=sorted({c["site"]} | {d["site"] for d in sup}), witnesses=len(w),
                   by_site={d["site"]: d["sentence"] for d in [c] + sup})
        (kept if len(w) >= min_sites else held).append(rec)
    kept.sort(key=lambda r: (-r["witnesses"], -(len(r["names"]) + len(r["numbers"]))))
    best = []
    for r in kept:                                            # a kept claim inside a fuller kept one is said once
        if not any(set(r["names"]) <= set(b["names"]) and set(r["numbers"]) <= set(b["numbers"]) for b in best):
            best.append(r)
    return best, held


def read(question: str, search, page, recent: bool = False, max_pages: int = MAX_PAGES, min_sites: int = 2) -> dict:
    """``search(query, recent) -> [Hit]``, ``page(url) -> {"text"} | {"robots"} | None``. The read's record: the
    query, every page (read or not, and why), the kept and the held claims."""
    q, subject = query(question), subject_of(question)
    hits = search(q, recent) or []
    pages, found, read_n = [], [], 0
    outlets = {w for h in hits for w in site_words(site_of(h.url))}
    for h in hits:
        site = site_of(h.url)
        if site is None:
            pages.append({"url": h.url, "site": None, "read": False, "why": "not a witness"})
            continue
        texts = [h.snippet, *getattr(h, "extra", [])]
        entry = {"url": h.url, "site": site, "read": False}
        if read_n < max_pages:
            got = page(h.url)
            read_n += 1
            if got and got.get("text"):
                texts.append(got["text"]); entry["read"] = True
            else:
                entry["why"] = "robots.txt" if got and got.get("robots") else "did not load"
        sents = [s for t in texts for s in _SENT.split(" ".join((t or "").split())) if names_subject(s, subject)]
        cl = [c for c in (claims_of(s, site, h.url, subject, outlets) for s in sents[:400]) if c]
        entry["claims"] = len(cl)
        pages.append(entry)
        found += cl
    kept, held = tally(found, min_sites)
    return {"query": q, "recent": recent, "subject": subject, "hits": len(hits), "pages": pages,
            "kept": kept[:5], "held": held, "pages_read": read_n, "outlets": sorted(outlets)}
