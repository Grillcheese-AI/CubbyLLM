"""Order 0139: the words a firm's question is matched by (English and French), for ``answer.py``.

- ``tokens``: accents folded, lower case, French elisions dropped (``l'``, ``d'``, ``qu'``); a code or a date keeps
  its hyphens (``p-2405``, ``inv-25-049``, ``2025-03-19``, ``part-time``), and its parts are matched too.
- ``stem``: two light suffix strips (``approval`` / ``approved`` -> ``approv``); two stems match when equal, or when
  the shorter (five letters or more) begins the longer (``submit`` / ``submitted``).
- ``found``: a word, or one of its ``GLOSSARY`` group (an office's words in English and French: email / courriel,
  chair / preside, owner / owns), among a set of stems.
- ``ask``: a question's content words (all must be found), its type words (the kind of answer it wants: a figure, a
  sum, a date, a time, a length; they need not be found, and they pick a table's column), the answer's type, the
  asked noun ("the plate of ...", "which lab ..."), its numbers and codes, and its months and weekdays.

Words that say nothing of the topic are dropped: function words and pronouns, question words, the firm's own words
("firm", "company", "our"), the generic verbs ("get", "need", "have") and the passing qualifiers ("new", "last").
"May" is the month after a day or before a year ("2 May", "May 2025"), else the verb.

Wired: WIRED (``answer.py`` imports it).
"""
from __future__ import annotations

import re
import unicodedata

__wiring__ = "WIRED"

STOP = set("""a an the of to in on at for from by with about into onto over under is are was were be been being am do
does did done have has had having can could may might must shall should will would i me my you your we us our it its
this that these those there here what which who whom whose when where why how and or not no any some each every all
than then so if as up out off yes also just only very there's what's it's let s t
firm firms company companys brightwater someone something anyone anything
get gets got getting need needs needed make makes made go goes went happen happens tell say says said take takes
taken took taking give gives given gave giving after before between within during above below per since until
toward towards through against among via he him his she her hers they them their theirs one ones new last latest current currently recent recently
le la les un une des du de au aux et ou en dans sur pour par avec sans est sont etait ete etre avoir ont quel quelle
quels quelles qui que quoi quand ou comment combien pourquoi ce cet cette ces son sa ses leur leurs notre nos votre
vos je tu il elle nous vous ils elles on y ne pas plus se peut peuvent doit doivent faut lui jusqu jusqu'ou lorsque
cas entreprise societe""".split())
# the kind of answer a word asks for; such a word need not be found in the passage, and it picks a table's column
TYPES = {"money": "cost costs price prices charge charges fee fees rate rates amount amounts sum budget paid pay "
                  "montant prix cout couts tarif tarifs taux honoraires",
         "number": "number numbers many much count numero nombre",
         "date": "date dates when quand due echeance",
         "time": "time hour heure",
         "length": "long length distance far wide width high height big large size longueur largeur hauteur taille",
         "frequency": "often frequently frequency"}
TYPE_OF = {w: t for t, ws in TYPES.items() for w in ws.split()}
MONTHS = ("january february march april may june july august september october november december janvier fevrier "
          "mars avril mai juin juillet aout septembre octobre novembre decembre monday tuesday wednesday thursday "
          "friday saturday sunday lundi mardi mercredi jeudi vendredi samedi dimanche").split()
_KIND = {w: set(MONTHS[:24]) for w in MONTHS[:24]} | {w: set(MONTHS[24:]) for w in MONTHS[24:]}


def same_kind(word: str) -> set[str]:
    """The other months (or weekdays) than ``word``, in both languages."""
    return _KIND.get(word, set()) - {word}


NUMBER_WORDS = set("one two three four five six seven eight nine ten eleven twelve fifteen twenty thirty hundred "
                   "thousand million half un deux trois quatre cinq six sept huit neuf dix vingt cent mille".split())
_TOK = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
_ELIDE = re.compile(r"\b(?:l|d|j|qu|n|s|c|m|t|jusqu|lorsqu)'")
_INVERT = re.compile(r"-(?:t-)?(?:il|elle|ils|elles|on|je|tu|nous|vous)\b")      # French inversion: peut-il -> peut
ROLES = set("""partner partners manager managers lead leads director directors owner owners accounts accountant chair
supervisor team officer administrator associe associee associes directeur directrice gestionnaire responsable comptable
president presidente staff employee employees personnel crew crews surveyor surveyors technician technicians
anyone everyone""".split())
_HEAD = re.compile(r"^(?:what|which|quel|quelle|quels|quelles)\s+(?:is|are|was|were|est|sont|etait)\s+"
                   r"(?:the\s+|le\s+|la\s+|les\s+|l')(?P<head>[a-z0-9'-]+(?:\s+[a-z0-9'-]+){0,2}?)\s+"
                   r"(?:of|for|on|in|at|de|du|des|d'|pour)\s")
_MAY = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+may\b|\bmay\s+\d|\b(?:in|of|on|until|by|since|from|early|late|mid)[- ]may\b")
# "which lab calibrated ...", "what checklist does ...": the noun after the question word is what is asked
_WHICH = re.compile(r"^(?:which|what|quel|quelle|quels|quelles)\s+(?P<head>[a-z-]+)\s+(?:is|are|was|were|does|do|did|"
                    r"will|would|can|could|has|have|had|est|sont|a|ont)\b")
# a noun that only qualifies the one before it: "email address" asks for the email, "adresse courriel" too
_QUALIFIER = {("email", "address"), ("e-mail", "address"), ("mail", "address"), ("adresse", "courriel"),
              ("adresse", "electronique"), ("phone", "line")}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.replace("’", "'").replace("‑", "-"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def tokens(s: str) -> list[str]:
    out = []
    for t in _TOK.findall(_ELIDE.sub("", _INVERT.sub("", fold(s)))):
        t = t[:-2] if t.endswith("'s") else t
        out.append(t)
    return out


def parts(t: str) -> list[str]:
    """A token and its parts: ``north-east`` -> north-east, north, east; ``phase2`` -> phase2, phase, 2."""
    out = [t] + [p for p in re.split(r"[-']", t) if p and p != t]
    return out + [p for q in list(out) for p in re.findall(r"[a-z]+|\d+", q) if p != q]


def _strip(t: str) -> str:
    for suf in ("ings", "ing", "ied", "ies", "ed", "es", "ly", "al", "s", "e"):
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            return t[: -len(suf)] + ("y" if suf in ("ied", "ies") else "")      # carries, carried -> carry
    return t[:-1] if t.endswith("ed") and len(t) == 4 else t                   # used -> use


def stem(t: str) -> str:
    """Two light strips, so that a word and its inflections meet: total, totale, totals -> tot; used, use -> us."""
    if any(c.isdigit() for c in t) or "-" in t:
        return t
    return _strip(_strip(t))


def bag(text: str) -> set[str]:
    """Every token of ``text``, its parts, and their stems."""
    return {stem(p) for t in tokens(text) for p in parts(t)}


# An office's words in both languages, and their near forms: a group's words stand for one another. A word may sit in
# two groups (securite: safety and security); "safety" then stands for securite, never for security.
GLOSSARY = """email courriel mail e-mail | extension poste ext | phone telephone tel cellulaire | address adresse |
level niveau | serial serie | owner owns owned responsible proprietaire responsable | chair chairs chaired chairperson
preside presides presided presidente | excluded exclude excludes exclusion exclusions exclu exclus | included include
includes inclusion inclus | staff employee employees personnel employe employes | meeting meetings reunion |
client clients customer customers | invoice invoices facture factures | paid payment paiement paye | due echeance |
vehicle vehicles vehicule | holiday holidays ferie | vacation vacances | training formation | policy politique |
supplier suppliers vendor fournisseur fournisseurs | project projet projets | fee fees honoraires | rate rates taux |
price prix | hour hours heure heures hourly | week weeks semaine semaines weekly | month months mois monthly |
year years annee annees yearly annual annuel | signed sign signature signe | approve approval approved approbation
approuve | book booked booking reserve reservation | office bureau | mileage kilometrage | allowance allocation
indemnite | expense expenses depense depenses frais | report reports rapport rapports | equipment equipement materiel |
calibration etalonnage | receiver recepteur | battery batteries batterie | request requests demande demandes |
manager gestionnaire | lead chef | partner partners associe associes | next prochain prochaine | name nom | safety securite |
security securite | archive archives archivage | record records dossier dossiers | kept keep retain retained retention
conserve conservation | deadline delai | notice avis preavis | cancel cancellation annulation | leave conge |
sick maladie | digital numerique | concern concerns preoccupation preoccupations | raise raised soulever souleve | conduct conduite |
gift gifts cadeau cadeaux | confidential confidentiel confidentielle | number numero | order commande | purchase achat"""
_ALTS: dict[str, set[str]] = {}
for _g in GLOSSARY.split("|"):
    for _w in _g.split():
        _ALTS.setdefault(stem(_w), set()).update(stem(x) for x in _g.split())


_OFFICE: dict[str, set[str]] | None = None


def _office() -> dict[str, set[str]]:
    """The general office glossary (``glossary_office.txt``), read once: stem -> its groups' stems."""
    global _OFFICE
    if _OFFICE is None:
        import pathlib
        _OFFICE = {}
        text = pathlib.Path(__file__).with_name("glossary_office.txt").read_text(encoding="utf-8")
        for line in text.splitlines():
            if line.strip() and not line.startswith("#"):
                group = {stem(x) for x in line.split()}
                for g in group:
                    _OFFICE.setdefault(g, set()).update(group)
    return _OFFICE


def alts(word: str) -> set[str]:
    """The word's stem and those of its glossary group; with ``CB_FIRM_GLOSSARY=1`` (order 0139, off by default) the
    general office glossary's too (EN and FR, both ways, framing words to header concepts)."""
    import os
    w = stem(word)
    extra = _office().get(w, set()) if os.environ.get("CB_FIRM_GLOSSARY") == "1" else set()
    return _ALTS.get(w, set()) | extra | {w}


def _found1(w: str, words: set[str]) -> bool:
    return w in words or (len(w) >= 5 and any(len(x) >= 5 and (x.startswith(w) or w.startswith(x)) for x in words))


def found(word: str, words: set[str]) -> bool:
    return any(_found1(w, words) for w in alts(word))


def ask(question: str) -> dict:
    """{content: [...], types: [...], want: the answer's type or None, codes: tokens with a digit}."""
    q = fold(question)
    toks = tokens(question)
    want = None
    if re.search(r"\bwho\b|\bqui\b", q):
        want = "who"
    elif re.search(r"\bwhat time\b|\bat what hour\b|\ba quelle heure\b", q):
        want = "time"
    elif re.search(r"\bwhen\b|\bquand\b|\bwhat date\b|\bby what date\b|\bon what date\b", q):
        want = "date"
    elif re.search(r"\bhow (?:many|much)\b|\bcombien\b|\bwhat amount\b", q):
        want = "number"
    elif re.search(r"\bhow (?:long|far|often)\b|\bwhat distance\b|\bwithin (?:what|how)\b", q):
        want = "measure"
    toks = [t for i, t in enumerate(toks) if not (i and (toks[i - 1], t) in _QUALIFIER)
            and not (i + 1 < len(toks) and (t, toks[i + 1]) in _QUALIFIER and t == "adresse")]
    content, types = [], []
    month_may = bool(_MAY.search(q))                  # "2 May", "May 2025", "in May": the month, not the verb
    for t in toks:
        if (t in STOP and not (t == "may" and month_may)) or (len(t) == 1 and not t.isdigit()):
            continue
        (types if t in TYPE_OF else content).append(t)
    kinds = [t for t in types if t not in ("number", "numbers", "numero")]    # a phone number, a serial number: a name
    if want is None and kinds:
        want = {"money": "number", "number": "number", "length": "measure", "frequency": "measure"}.get(
            TYPE_OF[kinds[0]], TYPE_OF[kinds[0]])
    m = _HEAD.match(q.strip()) or _WHICH.match(q.strip())
    head = [t for t in tokens(m.group("head")) if t in content] if m else []
    return {"content": content, "types": types, "want": want, "head": head,
            "codes": [t for t in content if any(c.isdigit() for c in t)],
            "when": [t for t in content if t in _KIND]}


def has_type(text: str, want: str | None, question_words: set[str]) -> bool:
    """Does ``text`` hold an answer of the wanted type that the question does not already hold?"""
    if want == "who":                       # a name the question does not hold, or a role (a partner, the chair)
        names = [w for i, w in enumerate(text.split()) if i and re.match(r"^\(?[A-ZÀ-Ý][a-zà-ÿ]", w)]
        names = [w for w in names if stem(tokens(w)[0]) not in question_words and tokens(w)[0] not in MONTHS]
        return bool(names) or bool({stem(r) for r in ROLES} & (bag(text) - question_words))
    if want is None:
        return bool(bag(text) - question_words)
    t = fold(text)
    new_digits = [d for d in re.findall(r"\d[\d,.:/ -]*\d|\d", t) if stem(d.strip()) not in question_words]
    words = set(tokens(text))
    if want == "number":
        return bool(new_digits) or bool(words & NUMBER_WORDS - question_words)
    if want == "measure":
        return bool(new_digits) or bool(words & NUMBER_WORDS - question_words) or "every" in words
    if want == "time":
        return bool(re.search(r"\b\d{1,2}(?::\d\d)?\s*(?:am|pm|h\b)|\bnoon\b|\bmidi\b|\b\d{1,2} ?h ?\d\d", t))
    if want == "date":
        return bool(new_digits) or any(m in words for m in MONTHS) or bool(
            re.search(r"\b(?:before|after|until|by|avant|apres)\b", t))
    return True
