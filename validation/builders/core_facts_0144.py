"""validation/builders/core_facts_0144.py -- order 0144's core facts: the main entities' facts, as the store holds them.

The main entities are ranked by the number of Wikipedias with an article on them (``sitelinks_0144.py``'s counts).
Each one's facts come from the hot store (the 2025-12-29 dump; Wikidata is CC0), by the rules Cowork approved on
2026-12-23:
- **kind:** person (P31 human), taxon (P31 taxon), event (a class under occurrence, Q1190554, within 6 subclass
  steps, not under time interval, Q186081, and dated by P585, P580 or P582: a sport is no event), work, place and organisation (the store's roots
  table), else other; the first in that order (place before organisation: a country reaches both).
- **properties:** the kind's list, in order; the first 8 an entity holds are its facts; at most 2 values a property
  (current before ended, then most Wikipedias).
- **values that change** (the time-sensitive set): kept with their date, "since <year>" (P580) or "in <year>" (P585);
  with none, a current holder is said "as of" the dump. An ended statement (P582) is kept, said "until <year>" or
  "from <year> until <year>" ("Paris was in the Kingdom of France until 1792"; Cowork, 2026-12-23), and marked
  ``ended``: those go to the held-out new-wording set too. An end with no readable year: no fact.
- **P31:** kept when its value has 30 or more Wikipedias; else the first class up P279, at most 2 steps, with 30 or
  more; else dropped.
- **left out:** anything ``wd_store_values.say`` cannot say; a value with no English (or ``mul``) label. A value with
  no French label keeps its English fact only.
``--pilot N`` builds the first N entities and writes the report (counts by kind, facts an entity, what each rule left
out) to ``validation/logs/``; the facts go to a local file. Frames, exposures and the held-out split are the full
build's.

    python validation/builders/core_facts_0144.py --pilot 1000
    python validation/builders/core_facts_0144.py --entities <draw.txt> --pilot 23000 --out <facts.local.jsonl>

``--entities`` walks a list in its order instead of the ranking (the development facts' draw, ``dev_facts_0144``);
its report is ``core_facts_0144_dev_<date>.json``.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import core_facts_rules_0144 as R  # noqa: E402  (Cowork's rulings of 2026-12-24)
__wiring__ = "STANDALONE"

PROPS = {  # Cowork approved, 2026-12-23 (inbox): the order is the priority
    "person": [569, 19, 570, 20, 27, 106, 800, 166, 69, 39, 26, 22, 25],
    "place": [31, 17, 131, 30, 36, 1082, 37, 38, 571, 2046, 35, 6],
    "organisation": [31, 571, 112, 159, 17, 452, 749, 576, 169, 1128],
    "work": [31, 50, 57, 86, 175, 170, 577, 136, 495, 407, 123],
    "event": [31, 585, 580, 582, 276, 17, 361, 710, 1120],
    "taxon": [225, 105, 171, 1843, 141, 183, 9714],
    "other": [31, 279, 361, 527, 571, 138, 17, 495]}
ORDER = ("person", "taxon", "event", "work", "place", "organisation", "other")   # place before organisation:
#   a country reaches the organisation root through "state" (the pilot of 2026-12-23 read France as an organisation)
MAX_FACTS, MAX_VALUES, MIN_P31, DUMP_YEAR = 8, 2, 30, "2025"
DATED = {580: "since", 585: "in"}
# Calendar items (a day, a month, a year, a decade, a century): every Wikipedia has one a day, so they crowd the top
CALENDAR = {"Q14795564", "Q47150325", "Q3186692", "Q577", "Q39911", "Q578", "Q36507", "Q47018901", "Q18602249"}
# Wikimedia's own pages, whose sitelinks top the count (the Main Page, templates, categories): never a main entity
INTERNAL = {"Q5296", "Q4167836", "Q11266439", "Q4167410", "Q13406463", "Q15184295", "Q14204246", "Q4663903",
            "Q17633526", "Q19842659", "Q20010800", "Q11753321", "Q15647814", "Q17362920", "Q21528878",
            "Q22808320", "Q24046192", "Q26267864", "Q56005592", "Q59541917", "Q97303168", "Q13442814"}


class Store:
    def __init__(self, ask, wp):
        self.ask, self.wp, self._e, self._lab = ask, wp, {}, {}
        self.props = {}
        for lang in ("en", "fr"):
            for lo in range(1, 14_001, 1000):
                got = ask({"op": "brief", "ids": [f"P{i}" for i in range(lo, lo + 1000)], "lang": lang}) or {}
                for p, b in got.items():
                    self.props.setdefault(int(p[1:]), {})[lang] = b.get("label")
                    self.props[int(p[1:])]["datatype"] = b.get("datatype")

    def get(self, q: str) -> dict:
        if q not in self._e:
            self._e[q] = self.ask({"op": "get", "id": q, "nodes": True}) or {}
        return self._e[q]

    def labels(self, ids, lang: str) -> dict:
        want = [i for i in set(ids) if (i, lang) not in self._lab]
        for lg in (lang, "mul"):
            got = (self.ask({"op": "labels", "ids": want, "lang": lg}) or {}) if want else {}
            for i, v in got.items():
                if isinstance(v, str):
                    self._lab[(i, lang)] = v
            want = [i for i in want if (i, lang) not in self._lab]
        for i in want:
            self._lab[(i, lang)] = None
        return {i: self._lab[(i, lang)] for i in ids}

    def items(self, q: str, pid: int) -> list[str]:
        return [s["value"]["entity"] for s in self.get(q).get("statements", []) if s.get("pid") == pid
                and s.get("best") and isinstance(s.get("value"), dict) and "entity" in s["value"]]

    def n(self, q: str) -> int:
        i = int(q[1:]) if q[1:].isdigit() else -1
        return int(self.wp[i]) if 0 <= i < len(self.wp) else 0


def kind_of(st: Store, q: str, roots) -> str:
    classes = st.items(q, 31)
    if "Q5" in classes:
        return "person"
    if "Q16521" in classes:
        return "taxon"
    seen, front = set(classes), list(classes)
    for _ in range(6):
        front = [c for f in front for c in st.items(f, 279) if c not in seen]
        seen |= set(front)
    dated = any(s.get("pid") in (585, 580, 582) for s in st.get(q).get("statements", []))
    if "Q1190554" in seen and "Q186081" not in seen and dated:   # an occurrence with a date of its own: not a month,
        return "event"                                           # not a sport or a religion ("hobby", "sport")
    got = set().union(*(roots.of(c) for c in classes)) if roots is not None and classes else set()
    for k, root in (("work", "work"), ("place", "place"), ("organisation", "organisation")):   # a state reaches both
        if root in got:
            return k
    return "other"


def _p31(st: Store, v: str, why: collections.Counter) -> str | None:
    if st.n(v) >= MIN_P31:
        why["p31_kept"] += 1
        return v
    front = [v]
    for step in (1, 2):
        front = [c for f in front for c in st.items(f, 279)]
        best = max(front, key=st.n, default=None)
        if best is not None and st.n(best) >= MIN_P31:
            why[f"p31_up_{step}"] += 1
            return best
    why["p31_dropped"] += 1
    return None


def _ent(s: dict) -> str:
    v = s.get("value")
    return v.get("entity", "") if isinstance(v, dict) else ""      # "somevalue" / "novalue" are strings


def _span(s: dict, nodes: dict, vals) -> dict | None:
    """An ended statement's "until <end>" (with "from <start>" when it has one), or None: its end has no readable year."""
    qn = dict(s.get("hot_qualifier_nodes", []))
    said = {}
    for qp, qv in s.get("hot_qualifiers", []):
        if qp in (580, 582) and isinstance(qv, dict) and "typed" in qv:
            said[qp] = vals.say_time(qv["typed"][0], nodes.get(qn.get(qp) or ""))
    if not said.get(582):
        return None
    return {"how": "from_until", "from": said[580], "date": said[582]} if said.get(580) else {"how": "until",
                                                                                              "date": said[582]}


def facts(st: Store, q: str, kind: str, why: collections.Counter) -> list[dict]:
    from cubbyllm.worlds import wd_store_values as vals
    from cubbyllm.worlds.hdc_world import TIME_SENSITIVE
    ts = {int(p[1:]) for p in TIME_SENSITIVE}
    e = st.get(q)
    nodes = e.get("nodes", {})
    out: list[dict] = []
    gone, own = R.gone(e), R.own_labels(e, st, q)
    for pid in PROPS[kind]:
        if pid == R.HEAD_OF_STATE and not R.sovereign(st, q):    # "the head of state of Andorra la Vella"
            why["p35_not_a_state_dropped"] += 1
            continue
        if len(out) >= MAX_FACTS:
            why["cut_at_8_facts"] += 1
            break
        meta = st.props.get(pid, {})
        sts = [s for s in e.get("statements", []) if s.get("pid") == pid]
        keep = [s for s in sts if vals.kept(s, pid in ts)]
        why["ended_or_not_best"] += len(sts) - len(keep)
        ended = {id(s): _span(s, nodes, vals) for s in keep
                 if any(qp == vals.END_TIME for qp, _v in s.get("hot_qualifiers", []))}
        if any(v is None for v in ended.values()):       # an end with no readable year: no fact
            why["ended_no_year_dropped"] += sum(v is None for v in ended.values())
            keep = [s for s in keep if ended.get(id(s), 1) is not None]
        if pid == 31:
            keep = [{**s, "value": {"entity": c}} for s in keep if _ent(s) for c in [_p31(st, _ent(s), why)] if c]
        moved = set()
        if pid in (R.BIRTHPLACE, R.DEATHPLACE):            # a hospital, a residence: the town it is in
            for i, s in enumerate(keep):
                if _ent(s) and (c := R.settle(st, _ent(s))) and c != _ent(s):
                    keep[i] = {**s, "value": {"entity": c}}
                    moved.add(id(keep[i]))
                    if id(s) in ended:
                        ended[id(keep[i])] = ended[id(s)]
                    why["place_moved_up_p131"] += 1
                elif _ent(s) and c is None:
                    why["place_no_settlement_kept"] += 1
        if any(isinstance(s.get("value"), dict) and "mono" in s["value"] for s in keep):   # one a language
            keep = [s for lg in (("en", "mul"), ("fr",)) for s in [next((s for s in keep if "mono" in s["value"]
                                                                          and s["value"]["mono"][1] in lg), None)] if s]
        ents = [_ent(s) for s in keep if _ent(s)]
        keep.sort(key=lambda s: (id(s) in ended, -st.n(_ent(s))))   # current values first; ended ones fill what is left
        if len(keep) > MAX_VALUES:
            why["cut_at_2_values"] += len(keep) - MAX_VALUES
            keep = keep[:MAX_VALUES]
        en, fr = st.labels(ents, "en"), st.labels(ents, "fr")
        said_here: set = set()
        for s in keep:
            if len(out) >= MAX_FACTS:
                why["cut_at_8_facts"] += 1
                break
            v = s["value"]
            node = nodes.get(s.get("value_node") or "")
            said, said_fr = R.say_both(vals, v, node, meta.get("datatype"), en, fr)
            said, said_fr = R.not_own_label(pid, said, own[0]), R.not_own_label(pid, said_fr, own[1])
            if said is None and said_fr is None:
                why["unsayable"] += 1
                continue
            if (said or said_fr) in said_here:                        # two classes walked up to one ("state", "state")
                why["duplicate_value"] += 1
                continue
            said_here.add(said or said_fr)
            why["no_french_value"] += said_fr is None
            why["no_english_value"] += said is None
            when = ended.get(id(s))                      # Cowork, 2026-12-23: kept, said "until <year>"
            if when is not None:
                why["ended_until"] += 1
            elif pid in ts:
                for qp, qv in s.get("hot_qualifiers", []):
                    if qp in DATED and isinstance(qv, dict) and "typed" in qv:
                        node = dict(s.get("hot_qualifier_nodes", [])).get(qp)
                        y = vals.say_time(qv["typed"][0], nodes.get(node or ""))
                        if y:
                            when = {"how": DATED[qp], "date": y}
                            break
                when = when or ({"how": "past"} if gone else {"how": "as_of", "date": DUMP_YEAR})
                why[f"dated_{when['how']}"] += 1
            out.append({"q": q, "kind": kind, "pid": pid, "subject_en": own[0], "subject_fr": own[1],
                        "rel_en": meta.get("en"), "rel_fr": meta.get("fr"),
                        "value_id": _ent(s) or None, "value_en": said, "value_fr": said_fr, "when": when,
                        "ended": id(s) in ended, "moved": id(s) in moved})                # ended facts go to the held-out new-wording set too
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", type=int, default=1000)
    ap.add_argument("--counts", default=None, help="wikipedias_per_item.npy (default: beside the store)")
    ap.add_argument("--entities", default=None, help="Q-ids, one a line, walked in that order (dev_facts_0144's draw)")
    ap.add_argument("--out", default=None, help="the facts' local file (default: the pilot's)")
    ap.add_argument("--drop", default=None, help="Q-ids left out: the fictional (entity_worlds_0144 --items; 01:49)")
    a = ap.parse_args(argv)
    drop = set(open(a.drop, encoding="utf-8").read().split()) if a.drop else set()
    import numpy as np
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    from cubbyllm.worlds.wd_store_roots import Roots
    store = value("CUBBY_WD_STORE")
    counts = a.counts or os.path.join(os.path.dirname(os.path.normpath(store)), "wikidata_sitelinks",
                                      "wikipedias_per_item.npy")
    wp = np.load(counts)
    st = Store(StoreClient(value("CUBBY_WDSTORE_EXE"), store).ask, wp)
    roots = Roots(rp) if os.path.exists(rp := os.path.normpath(store) + ".roots.sqlite") else None
    why, kinds, per, absent, rows = collections.Counter(), collections.Counter(), [], 0, []
    walk = ([int(t.strip()[1:]) for t in open(a.entities, encoding="utf-8") if t.strip()] if a.entities
            else np.argsort(wp)[::-1])
    for i in walk:
        if len(per) >= a.pilot:
            break
        q = f"Q{int(i)}"
        if q in drop or not st.get(q).get("found"):              # the next in the walk takes a dropped one's place
            why["skipped_fictional"] += q in drop
            absent += q not in drop
            continue
        if q in INTERNAL or set(st.items(q, 31)) & INTERNAL:
            why["skipped_wikimedia_internal"] += 1
            continue
        if set(st.items(q, 31)) & CALENDAR:
            why["skipped_calendar"] += 1
            continue
        k = kind_of(st, q, roots)
        got = facts(st, q, k, why)
        kinds[k] += 1
        per.append(len(got))
        rows += got
        if len(st._e) > 200_000:
            st._e.clear()
    day, tag = datetime.date.today().isoformat(), "dev" if a.entities else "pilot"
    pathlib.Path(a.out or ROOT / "validation" / "core_facts_0144_pilot.local.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    rep = {"entities": len(per), "top_items_absent_from_store": absent, "by_kind": dict(kinds),
           "facts": len(rows), "facts_per_entity": {"mean": round(sum(per) / max(1, len(per)), 2),
                                                    "hist": dict(sorted(collections.Counter(per).items()))},
           "by_kind_facts": dict(collections.Counter(r["kind"] for r in rows)), "rules": dict(why),
           "wikipedias_min_kept": min(int(wp[int(r["q"][1:])]) for r in rows) if rows else None,
           "counts_source": json.loads(pathlib.Path(counts).with_suffix(".json").read_text(encoding="utf-8")),
           "store_dump": "2025-12-29", "sample": rows[:: max(1, len(rows) // 12)][:12]}
    out = ROOT / "validation" / "logs" / f"core_facts_0144_{tag}_{day}.json"
    out.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("entities", "by_kind", "facts", "facts_per_entity", "rules")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
