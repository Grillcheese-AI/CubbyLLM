"""b2_items -- order 0095: the book's exercises (``b2_book``) as scoreable items, each a set of whole sentences of which
the key's is the right one. Three kinds:

- ``four``: four options A to D, the carrier's one gap ("___") filled with each;
- ``circle``: "circle the correct word (or phrase)": the options written in the sentence, split at the slash. The key
  prints the right option whole; the other's extent is read by a rule, never by the model: from the slash outwards,
  over auxiliaries, adverbs, negations and the key's own words, up to the word that shares the key's stem ("usually
  goes / is usually going": "going"); a one-word key whose stem nothing shares swaps one word. No rule, no item:
  dropped as "extent unclear". An item with several slashes is one choice a slash, the other slashes as keyed;
- ``box``: a gap-fill whose exercise gives a word box (the box is the option set); a key outside the box (a changed
  form) drops the item.

Passages ("(1) ___" gaps in a text, the options after it, or the box above it) are scored on the sentence the gap is
in, its other gaps filled as keyed. An item without its gap marker (the conversion lost it) is dropped, never
guessed; so is one whose key does not read. Every drop has a reason; everything else is "not scored" by its task.

Wired: STANDALONE (order 0095's builder: ``build_b2_test.py``).
"""
from __future__ import annotations

import re

__wiring__ = "STANDALONE"

GAP = re.compile(r"_{2,}")
OPTS = re.compile(r"\bA\. (.+?) B\. (.+?) C\. (.+?) D\. (.+?)\s*$")
AUX = set("""do does did don't doesn't didn't is are am was were isn't aren't wasn't weren't has have had hasn't haven't
hadn't will won't would wouldn't can can't could couldn't shall should shouldn't may might must mustn't be been being
not never always usually often really already just still ever sometimes generally rarely also 's 're 'm 've 'd 'll
going to a an the""".split())
ARTICLES = ("a", "an", "the")
IRREGULAR = """be was were been is are am|become became|begin began begun|break broke broken|bring brought|build built|
buy bought|catch caught|choose chose chosen|come came|cut|do did done does|draw drew drawn|drink drank drunk|drive drove
driven|eat ate eaten|fall fell fallen|feel felt|fight fought|find found|fly flew flown|forget forgot forgotten|get got
gotten|give gave given|go went gone goes|grow grew grown|have had has|hear heard|hide hid hidden|hit|hold held|keep kept|
know knew known|lay laid|lead led|leave left|lend lent|let|lie lay lain|lose lost|make made|mean meant|meet met|pay paid|
put|read|ride rode ridden|ring rang rung|rise rose risen|run ran|say said|see saw seen|sell sold|send sent|set|shake shook
shaken|shine shone|shoot shot|show showed shown|shut|sing sang sung|sink sank sunk|sit sat|sleep slept|speak spoke spoken|
spend spent|stand stood|steal stole stolen|stick stuck|strike struck|swim swam swum|take took taken|teach taught|tear tore
torn|tell told|think thought|throw threw thrown|understand understood|wake woke woken|wear wore worn|win won|write wrote
written"""
BASE = {f: grp.split()[0] for grp in IRREGULAR.replace("\n", " ").split("|") for f in grp.split()}


def _w(s: str) -> str:
    return re.sub(r"^[^\w']+|[^\w']+$", "", s.lower())


def _stem(w: str) -> str:
    w = _w(w).split("'")[0]
    for suf in ("ying", "ies", "ing", "ied", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            w = w[: -len(suf)] + ("y" if suf in ("ies", "ied", "ying") else "")
            if len(w) >= 3 and w[-1] == w[-2] and w[-1] not in "aeiouls":     # "getting" -> "get"
                w = w[:-1]
            break
    return w


def _base(w: str) -> str:
    lw = _w(w).split("'")[0]
    return BASE.get(lw) or BASE.get(_stem(w)) or _stem(w)


def _same(a: str, b: str) -> bool:
    """The same word by stem ("goes" / "going"), its first three letters, or its irregular forms ("saw" / "seeing")."""
    sa, sb = _base(a), _base(b)
    return bool(sa) and bool(sb) and (sa == sb or (min(len(sa), len(sb)) >= 3 and sa[:3] == sb[:3]))


def _verbal(w: str) -> bool:
    """An -ing, -ed or -en form, or an irregular past form: a word that may take an auxiliary before it."""
    lw = _w(w)
    return lw.endswith(("ing", "ed", "en")) or (lw in BASE and BASE[lw] != lw)


def _alt(side: list[str], key: list[str], forward: bool) -> int | None:
    """How many words of `side` (read outwards from the slash: forward for the right side) the other option takes:
    auxiliaries, adverbs and the key's own words, until each of the key's content words has its match by stem; or,
    with no match, one content word after as many function words as the key starts with ("an announcer" / "a
    commentator"). Read backwards (the option starts further left), the function words before the match go with it
    as many as the key starts with ("does stop" / "is stopping"; "a cold" / "the cold", an article ending them). A
    bare key with a verb form and an auxiliary before it ("leaves" / "is leaving", "getting" / "was being") is
    unclear: the auxiliary may be the sentence's. None when unclear."""
    kw = {_w(k) for k in key} | {p for k in key for p in _w(k).split("'") if p}
    todo = [k for k in key if _w(k) not in AUX]
    seq = side if forward else side[::-1]
    lead = next((i for i, k in enumerate(key) if _w(k) not in AUX), len(key))   # the key's leading function words
    n = hit = 0
    for w in seq[:8]:
        lw = _w(w)
        if not lw or not todo:
            break
        j = next((j for j, c in enumerate(todo) if _same(w, c)), None)
        if j is not None:
            todo.pop(j)
            n, hit = n + 1, hit + 1
        elif lw in AUX or lw in kw or lw.split("'")[0] in kw:
            n += 1
        else:
            break
    if not hit:                                     # one content word in the key: one in the other option
        if len(todo) != 1:
            return None
        f = 0
        while forward and f < len(seq) and _w(seq[f]) in AUX:
            f += 1
        if f != (lead if forward else 0) or f >= len(seq) or not _w(seq[f]) or _w(seq[f]) in AUX:
            return None
        n = f + 1
    if not forward:
        if lead == 0:                               # a bare key: a bare other option, unless that is unclear
            before = _w(seq[n]) if n < len(seq) else ""
            if before in AUX and before not in ARTICLES + ("to", "going") and _verbal(seq[0]):
                return None
            return n
        nouns = all(_w(k) in ARTICLES for k in key[:lead])    # "a cold" / "the cold": an article ends the run
        run = 0
        for w in seq[n:n + 4]:
            if _w(w) not in AUX:
                break
            run += 1
            if nouns and _w(w) in ARTICLES:
                break
        if run > lead or (not hit and run != lead):     # no stem matched: the same shape as the key, or none
            return None
        n += run
    return n


def _split(text: str) -> list[str]:
    """Words with the sentence's punctuation as tokens of its own ("earning?" -> "earning", "?"); "/" stays on."""
    text = re.sub(r"(?<=[^\s/])([,.?!;:]+['\"]?)(?=\s|/|$)", r" \1", text)     # "clearer,'" -> "clearer ,'"
    return text.split()


def _join(toks: list[str]) -> str:
    return re.sub(r" ([,.?!;:]+['\"]?)(?=\s|$)", r"\1", " ".join(toks))


def circle(text: str, answer: str) -> list[list[str]] | str:
    """[[the keyed sentence, the other(s)]] a choice (a slash, or a chain "a/ an/ the" of one-word options), or the
    reason it is dropped."""
    toks = _split(text)
    slashes = [i for i, t in enumerate(toks) if t.endswith("/")]
    keys = [k.strip() for k in answer.split("/")]
    groups, i = [], 0
    while i < len(slashes):                        # a chain: one word options, each but the last ending in "/"
        j = i
        while j + 1 < len(slashes) and slashes[j + 1] == slashes[j] + 1:
            j += 1
        groups.append(slashes[i:j + 1])
        i = j + 1
    if len(groups) == 1 and len(keys) == 2:
        return "both options keyed right"
    if not groups or len(keys) != len(groups):
        return "slashes and key differ"
    clean = [t.rstrip("/") for t in toks]
    choices, prev = [], 0                          # each: [(lo, hi) of each option], the keyed one's index
    for g, grp in enumerate(groups):
        k = keys[g].split()
        low = [_w(x) for x in k]
        if len(grp) > 1:
            opts = [(s, s + 1) for s in grp] + [(grp[-1] + 1, grp[-1] + 2)]
            at = [o for o, (lo, _hi) in enumerate(opts) if [_w(clean[lo])] == low]
            if len(at) != 1:
                return "key not among the options"
            choices.append((opts, at[0]))
        else:
            s = grp[0]
            nxt = groups[g + 1][0] + 1 if g + 1 < len(groups) else len(toks)
            left, right = clean[prev:s + 1], toks[s + 1:nxt]
            if [_w(x) for x in left[-len(k):]] == low:
                m = _alt(right, k, True)
                if m is None:
                    return "extent unclear"
                choices.append(([(s + 1 - len(k), s + 1), (s + 1, s + 1 + m)], 0))
            elif [_w(x) for x in right[:len(k)]] == low:
                m = _alt(left, k, False)
                if m is None:
                    return "extent unclear"
                choices.append(([(s + 1 - m, s + 1), (s + 1, s + 1 + len(k))], 1))
            else:
                return "key not at the slash"
        prev = groups[g][-1] + 1

    def sentence(pick: dict) -> str:
        skip = set()
        for g, (opts, keyed) in enumerate(choices):
            keep = pick.get(g, keyed)
            for o, (lo, hi) in enumerate(opts):
                if o != keep:
                    skip |= set(range(lo, hi))
        return _join([t for j, t in enumerate(clean) if j not in skip])
    out = []
    for g, (opts, keyed) in enumerate(choices):
        out.append([sentence({})] + [sentence({g: o}) for o in range(len(opts)) if o != keyed])
    return out


SENT = re.compile(r"(?<=[.?!])\s+(?=[A-Z\"'(])|(?<=[.?!]['\"])\s+(?=[A-Z\"'(])")   # after a closing quote too


def fill(carrier: str, option: str) -> str:
    """The carrier's gap filled: "no word" leaves it empty; at a sentence's start the option takes a capital."""
    opt = "" if option.strip().lower() in ("no word", "-", "\u2013", "no article") else option.strip()
    if opt and re.match(r"^\W*_{2,}", carrier):
        opt = opt[0].upper() + opt[1:]
    out = GAP.sub(lambda _m: opt, carrier, 1)
    return re.sub(r"\s{2,}", " ", out).strip()


def four(text: str, answer: str) -> list[str] | str:
    m = OPTS.search(text)
    if not m:
        return "no options"
    carrier = text[:m.start()].strip()
    if len(GAP.findall(carrier)) != 1:
        return "gap lost" if not GAP.search(carrier) else "several gaps"
    k = answer.strip()[:1]
    if k not in "ABCD" or not k:
        return "key not a letter"
    opts = [o.strip() for o in m.groups()]
    i = "ABCD".index(k)
    return [fill(carrier, opts[i])] + [fill(carrier, o) for j, o in enumerate(opts) if j != i]


def box(text: str, answer: str, words: list[str]) -> list[str] | str:
    if len(GAP.findall(text)) != 1:
        return "gap lost" if not GAP.search(text) else "several gaps"
    keys = [k.strip().lower() for k in answer.split("/")]
    lw = [w.lower() for w in words]
    hit = next((k for k in keys if k in lw), None)
    if hit is None:
        return "key not in the box"
    i = lw.index(hit)
    return [fill(text, words[i])] + [fill(text, w) for j, w in enumerate(words) if j != i]


def passage_sentence(body: str, n: int, fill: dict) -> str | None:
    """The sentence holding gap (n) with "___" at it, its other gaps filled from `fill` ({m: word}); None when not."""
    marks = re.compile(r"\((\d{1,2})\)\s*(?:_{2,})?")
    for s in SENT.split(body):
        if re.search(rf"\({n}\)", s):
            def sub(m):
                k = int(m.group(1))
                return "___" if k == n else fill.get(k, "\0")
            out = marks.sub(lambda m: sub(m) + " ", s)
            out = re.sub(r"\s+", " ", out).strip()
            return None if "\0" in out else re.sub(r" ([,.?!;:])", r"\1", out)
    return None


def passage_circle(body: str, n: int, keys: dict) -> list[str] | str:
    """The choice at gap (n) of a passage written "(n) word/ word": [the keyed sentence, the other(s)] of the sentence
    it is in, the sentence's other choices as keyed; or the reason it is dropped."""
    marks = re.compile(r"\((\d{1,2})\)\s*")
    for s in SENT.split(body):
        at = [int(m) for m in marks.findall(s)]
        if n in at:
            if any(m not in keys for m in at):
                return "no key"
            got = circle(marks.sub("", s), "/".join(keys[m] for m in at))
            return got if isinstance(got, str) else got[at.index(n)]
    return "passage gap not found"
