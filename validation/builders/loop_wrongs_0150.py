"""Order 0150: the set for the loop's two known wrongs -- A, the subject taken from the wrong word; B, a present fact
said "at one point". Truth comes only from the store (`wdstore serve`, Wikidata CC0); no model supplies any.

**A (240):** people (kind Q5) from the store's input (`wikidata_0109`'s sitelinked file), six classes of 40 by the
label's form: epithet, ordinal, particle, title, short shared surname (a 2-4 letter surname that is itself another
item's label), and the control (two plain words, the surname no item's label). In each class question j is in
English when j is even and French when odd, and asks the place of birth (P19) when (j // 2) is even, else the date
(P569). A label is kept when the store's name lookup gives that one item and nothing else, and the item has exactly
one truthy statement on the relation (a date at day precision, as the store says it). Recorded beside it, never
filtered: the label's words that are another item's label (the trap), and whether its last word is one (both of
0017's failures seeded the last word: "ancien", "bau"). A title is kept only when its word is not one of the item's
given names (P735: "Reine Davies", "Pope Yeatman" are names) and the item holds a title: a canonization status
(P411), a noble title (P97) or an office (P39).

**B (150):** sovereign states (kind Q3624078): 100 asked their capital (P36), currency (P38) or official language
(P37) in turn, kept where the store holds exactly one truthy statement with no end time, recording whether it also
holds an ended one. For B the state's name need not name one item (the namesake count is recorded beside): the
subject is not what B measures, and full Wikidata shares nearly every country's name ("France" is 50 items). Former states (kind Q3024240): 50 in two strata of 25 (the order's
amendment, 2026-12-23), asked in the present the same way: **by statements**, every statement on the relation has
an end time (official language wherever it qualifies, then capital and currency in turn); **by the state's end**, a
truthy dissolution date (P576) while the relation's best statement has no end time (capital, currency, official
language in turn). Both facts (dissolved; every statement ended) are recorded on every B2 question.

Candidates are taken in the order of SHA-256 of `0150:<class>:<Q-id>`, the first that pass. Written: `set.jsonl`
(one question a line, its truth) and its sha256, printed.

    python -I validation/builders/loop_wrongs_0150.py <sitelinked.jsonl> <entities_all.jsonl> <out dir>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
__wiring__ = "STANDALONE"

FORMS = {
    "epithet": re.compile(r"\s(the (Elder|Younger|Great)|l'Ancien|le Jeune|le Grand|l'Aîné|le Vieux)$"),
    "ordinal": re.compile(r"\s(II|III|IV|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV|XV|XVI)$"),
    "particle": re.compile(r"^\S+ (de|van|von|da|di|du|del|der|den|le|la|ten|ter|y) \S+$"),
    "title": re.compile(r"^(Saint|Sainte|St\.|Pope|Pape|Queen|King|Reine|Roi|Prince|Princess|Princesse|Duke|Duc|"
                       r"Duchess|Duchesse|Emperor|Empereur|Empress|Impératrice|Sultan|Cardinal|Lord|Lady|Sir) \S"),
}
PLAIN = re.compile(r"^[A-ZÀ-Ý][a-zà-ÿ]+ [A-ZÀ-Ý][a-zà-ÿ]+$")
A_CLASSES = ("epithet", "ordinal", "particle", "title", "short_surname", "control")
A_ASK = {("en", "P19"): "What was the place of birth of {s}?", ("en", "P569"): "What was the date of birth of {s}?",
         ("fr", "P19"): "Quel était le lieu de naissance de {s} ?", ("fr", "P569"): "Quelle était la date de naissance de {s} ?"}
B_ASK = {("en", "P36"): "What is the capital of {s}?", ("en", "P38"): "What is the currency of {s}?",
         ("en", "P37"): "What is the official language of {s}?",
         ("fr", "P36"): "Quelle est la capitale de {s} ?", ("fr", "P38"): "Quelle est la monnaie de {s} ?",
         ("fr", "P37"): "Quelle est la langue officielle de {s} ?"}
STATE, FORMER, HUMAN = "Q3624078", "Q3024240", "Q5"
# Marked by eye before the read (order 0150's amendment, 2026-12-23): the title class's labels whose title word is a
# name, not a title ("St. Clair" is a given name; "Sultan" is one). Reported with and without them; none removed.
TITLE_IS_NAME = {"Q7587557": "St. Clair Augustine Mulholland", "Q12216469": "Sultan bin Turki II bin Abdulaziz Al Saud"}
END = 582
DAY = re.compile(r"^\d{1,2} [A-Z][a-z]+ -?\d+$")


def order(cls: str, qid: str) -> str:
    return hashlib.sha256(f"0150:{cls}:{qid}".encode()).hexdigest()


def a_class(label: str) -> str | None:
    """The label's form, or None. A short or plain two-word name is decided later by the store (its surname)."""
    for k, p in FORMS.items():
        if p.search(label):
            return k
    return "two_word" if PLAIN.match(label) else None


def scan(path: str) -> dict:
    """A's candidates {(form, lang): [(qid, label)]} from the store's input (people with a page)."""
    a = {}
    for line in open(path, encoding="utf-8"):
        try:
            e = json.loads(line)
        except ValueError:                               # the partial file's cut last line
            continue
        kinds = e.get("kinds", [])
        if HUMAN in kinds:
            for lang, rank, text in e["names"]:
                if rank == 0 and lang in ("en", "fr"):
                    k = a_class(text)
                    if k:
                        a.setdefault((k, lang), []).append((e["id"], text))
    return a


def scan_states(path: str) -> tuple[list, list]:
    """(sovereign states, former states) from the store's full input (the partial file has too few)."""
    states, former = [], []
    for line in open(path, encoding="utf-8"):
        if STATE not in line and FORMER not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        kinds = e.get("kinds", [])
        if STATE in kinds:
            states.append(e["id"])
        elif FORMER in kinds:
            former.append(e["id"])
    return states, former


class Store:
    """The store's own answers, through `wdstore serve` (the exe and the folder from the local paths)."""

    def __init__(self):
        from cubby_serve.board.store_client import StoreClient
        from cubbyllm.local_paths import value
        self.ask = StoreClient(value("CUBBY_WDSTORE_EXE"), value("CUBBY_WD_STORE")).ask
        self._e = {}

    def items(self, text: str) -> set:
        return {h["id"] for h in (self.ask({"op": "name", "text": text}) or {}).get("hits", [])}

    def entity(self, qid: str) -> dict:
        if qid not in self._e:
            self._e[qid] = self.ask({"op": "get", "id": qid, "nodes": True}) or {}
        return self._e[qid]

    def names(self, qid: str) -> list:
        """An item's EN, FR and mul labels and aliases (the answer is checked against any of them)."""
        return sorted({t for lang, rank, t in self.entity(qid).get("names", []) if lang in ("en", "fr", "mul") and rank < 2})

    def label(self, qid: str, lang: str) -> str | None:
        ns = self.entity(qid).get("names", [])
        for want in (lang, "mul"):
            for la, rank, t in ns:
                if la == want and rank == 0:
                    return t
        return None

    def truthy(self, qid: str, pid: int) -> list:
        return [s for s in self.entity(qid).get("statements", []) if s["pid"] == pid and s.get("rank") != 0]


def value_of(st: Store, qid: str, s: dict) -> dict | None:
    """A statement's truth: an item's id and names, or a date the store says at day precision."""
    from cubbyllm.worlds.wd_store_values import say_time
    v = s.get("value") or {}
    if "entity" in v:
        names = st.names(v["entity"])
        return {"id": v["entity"], "names": names} if names else None
    if "typed" in v:
        node = (st.entity(qid).get("nodes") or {}).get(s.get("value_node") or "")
        said = say_time(v["typed"][0], node)
        return {"date": v["typed"][0][:10].lstrip("+"), "said": said} if said and DAY.match(said) else None
    return None


def trap(st: Store, qid: str, label: str) -> list:
    """The label's words (and a two-word epithet) that are another item's label: the word the seed could take."""
    words = [w for w in re.split(r"[\s']+", label) if len(w) >= 2]
    words += [m.group(1) for m in [FORMS["epithet"].search(label)] if m]
    return sorted({w for w in words if st.items(w) - {qid}})


def a_fits(st: Store, cls: str, qid: str, label: str, pid: int):
    if st.items(label) != {qid}:
        return None
    if cls == "title":                                   # "Reine Davies", "Pope Yeatman": a given name, not a title
        word = label.split()[0]
        given = {n for s in st.truthy(qid, 735) if isinstance(s.get("value"), dict) and "entity" in s["value"]
                 for n in st.names(s["value"]["entity"])}
        if word in given or not any(st.truthy(qid, t) for t in (411, 97, 39)):   # a saint, a noble title, an office
            return None
    if cls in ("short_surname", "control"):
        sur = label.split()[1]
        shared = bool(st.items(sur) - {qid})
        if cls == "control" and shared:
            return None
        if cls == "short_surname" and not (2 <= len(sur) <= 4 and shared):
            return None
    best = [s for s in st.truthy(qid, pid) if s.get("best")]
    return value_of(st, qid, best[0]) if len(best) == 1 else None


def build_a(st: Store, cand: dict) -> list:
    out = []
    for cls in A_CLASSES:
        form = "two_word" if cls in ("short_surname", "control") else cls
        pools = {lang: iter(sorted(cand.get((form, lang), []), key=lambda c: order(cls, c[0]))) for lang in ("en", "fr")}
        used = set()
        for j in range(40):
            lang, pid = ("en", "fr")[j % 2], (19, 569)[(j // 2) % 2]
            for qid, label in pools[lang]:
                if qid in used:
                    continue
                truth = a_fits(st, cls, qid, label, pid)
                if truth:
                    used.add(qid)
                    out.append({"id": f"a_{cls}_{j:02d}", "part": "A", "cls": cls, "lang": lang, "qid": qid,
                                "subj": label, "pid": f"P{pid}", "truth": truth, "trap": trap(st, qid, label),
                                "title_is_name": qid in TITLE_IS_NAME if cls == "title" else None,
                                "trap_last": bool(st.items(re.split(r"[\s']+", label)[-1]) - {qid}),
                                "text": A_ASK[(lang, f"P{pid}")].format(s=label)})
                    break
            else:
                raise SystemExit(f"A {cls}: the candidates ran out at question {j}")
    return out


def b_kind(st: Store, qid: str, pid: int) -> dict:
    """A state's statements on a relation, as B reads them: truthy, ended (an end time), current (best, not ended);
    dissolved (a truthy dissolution date, P576). An end stated as none ("novalue") is no end (order 0155, Cowork's
    ruling 1, 2026-12-25: Washington, D.C. as the US capital carries one; it was read as ended)."""
    ss = st.truthy(qid, pid)
    ended = [s for s in ss if any(q[0] == END and q[1] != "novalue" for q in s.get("hot_qualifiers", []))]
    best = [s for s in ss if s.get("best")]
    return {"ss": ss, "best": best, "now": [s for s in best if s not in ended], "all_ended": bool(ss) and len(ended) == len(ss),
            "ended_any": bool(ended), "dissolved": bool(st.truthy(qid, 576))}


def b_fits(cls: str, k: dict) -> bool:
    if cls == "b_current":
        return not k["dissolved"] and len(k["best"]) == 1 and len(k["now"]) == 1
    if cls == "b_ended_statements":                     # every statement on the relation carries an end time
        return k["all_ended"]
    if cls == "b_ended_state":                          # the state ended; its best statement carries none
        return k["dissolved"] and bool(k["best"]) and len(k["now"]) == len(k["best"])
    raise ValueError(cls)


def build_b(st: Store, ids: list, cls: str, pids: list, used: set) -> list:
    """B's class `cls`, question j on relation ``pids[j]``, in English when j is even; each question walks the
    candidates in the class's hash order, a state used once in B. Both B2 facts recorded on every ended question."""
    out, ranked = [], sorted(ids, key=lambda q: order(cls, q))
    for j, pid in enumerate(pids):
        lang = ("en", "fr")[j % 2]
        for qid in ranked:
            subj = st.label(qid, lang) if qid not in used else None
            if not subj:
                continue
            k = b_kind(st, qid, pid)
            if not b_fits(cls, k):
                continue
            if cls == "b_current":
                truth, extra = value_of(st, qid, k["now"][0]), {"ended_also": k["ended_any"]}
            else:
                vals = [value_of(st, qid, s) for s in k["ss"]]
                truth = {"ended": vals} if all(vals) else None
                extra = {"dissolved": k["dissolved"], "all_ended": k["all_ended"]}
            if truth:
                used.add(qid)
                out.append({"id": f"{cls}_{j:03d}", "part": "B", "cls": cls, "lang": lang, "qid": qid, "subj": subj,
                            "pid": f"P{pid}", "truth": truth, **extra,
                            "namesakes": len(st.items(subj)), "text": B_ASK[(lang, f"P{pid}")].format(s=subj)})
                break
        else:
            raise SystemExit(f"B {cls}: the candidates ran out at question {j}")
    return out


def b2_statement_pids(st: Store, former: list) -> list:
    """The by-statements stratum's 25 relations: official language for every former state where it qualifies (in the
    order's amendment of 2026-12-23: "only where it qualifies, with its count said"), then capital and currency in
    turn."""
    n37 = sum(1 for q in former if b_kind(st, q, 37)["all_ended"] and (st.label(q, "en") or st.label(q, "fr")))
    print("B2 by statements: official language qualifies on", n37, flush=True)
    return [37] * n37 + [(36, 38)[i % 2] for i in range(25 - n37)]


def main(argv=None) -> int:
    src, src_all, out = (argv or sys.argv[1:])[:3]
    cand = scan(src)
    states, former = scan_states(src_all)
    print({f"{k}:{lang}": len(v) for (k, lang), v in sorted(cand.items())}, len(states), "states", len(former), "former",
          flush=True)
    st = Store()
    used: set = set()
    rows = build_a(st, cand) + build_b(st, states, "b_current", [(36, 38, 37)[j % 3] for j in range(100)], used)
    rows += build_b(st, former, "b_ended_statements", b2_statement_pids(st, former), used)
    rows += build_b(st, former, "b_ended_state", [(36, 38, 37)[j % 3] for j in range(25)], used)
    os.makedirs(out, exist_ok=True)
    p = pathlib.Path(out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions;", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
