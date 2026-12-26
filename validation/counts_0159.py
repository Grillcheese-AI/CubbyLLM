"""validation/counts_0159.py -- order 0159's counts (items 1 and 2), offline, nothing built: how the stage
(`CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT`, `CB_PLACE_RELATION`) reads a question about an event, on the tree as frozen
in 0155 and on the reads already made (no read is made or scored again for a verdict).

- **a.** every question about an event (place and date of birth and of death) of the eight spent sets, by language,
  wording and outcome, from each set's latest stage read (0154's and 0156's have none: their latest read with both
  place flags, the tier off), with the tense the reader gives as the stage reads it (the turn's placed names out);
- **b.** 0155's `time_mismatch` rows: the reader's tense, the everyday form that matched and the tense it is filed
  under (`render` takes one), and what the time check parses (`question_forms.Forms`, the forms it holds);
- **c.** 0158's French `verb_after` rows: the span placed, any form matched, the seat's text (`seat_0159.py`'s log,
  when given), and what the time check does once a plan is had (the question with the true name out);
- **d.** "Quand est né(e) X ?": the sets' count, then made ones through the reader and the time check on a dated event;
- **e.** the present passive ("est situé", "est dirigé par"): the sets' and the everyday forms' count by relation, and
  what the reader gives;
- **f.** English: a wording read as the present on an event, in the sets and in the forms;
- **g.** the everyday forms of the four event relations, by language and tense, and which French wordings they take;
- **2.** 0155's "chef du gouvernement" rows refused `unknown_relation`: what the seat wrote, what the placement did.

    python validation/counts_0159.py [--seat validation/logs/seat_0159_<date>.json] --out validation/logs/counts_0159_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
os.environ.update({"CB_STATEMENT_TIME": "1", "CB_PLACE_SUBJECT": "1", "CB_PLACE_RELATION": "1"})   # the stage's readers

from counts_0155f import SETS as SPENT  # noqa: E402
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

LOGS = ROOT / "validation" / "logs"
SETS = dict(SPENT, **{"0155": "$CUBBY_DATASETS/benches/tier_0155/acceptance/set.jsonl"})
READ = {"0150": "reg0155_l0150_stage", "0152": "dev0155e_t0152_stage", "0153": "dev0155_s0153_stage",
        "0154": "reg0158_a0154_new", "0156": "reg0158_r0156_new", "0157": "reg0155_r0157_stage",
        "0158": "reg0155_r0158_stage", "0155": "tier0155_stage"}
STAGE_READ = {"0150", "0152", "0153", "0157", "0158", "0155"}
EVENT = {"P19": "place of birth", "P20": "place of death", "P569": "date of birth", "P570": "date of death"}
SCORER = {"0157": "0156", "0158": "0156", "0156": "0156"}
# "être" with a participle; the verbs that take "être" in a compound tense are a closed class of the language
ETRE_VERBS = ("né|née|nés|nées|mort|morte|morts|mortes|décédé|décédée|décédés|décédées|venu|venue|devenu|devenue|revenu|"
              "revenue|allé|allée|parti|partie|arrivé|arrivée|tombé|tombée|entré|entrée|rentré|rentrée|sorti|sortie|"
              "resté|restée|monté|montée|descendu|descendue|retourné|retournée|apparu|apparue|survenu|survenue")
PARTICIPLE = re.compile(r"\b(est|sont)(?:-(?:il|elle|ils|elles))?\s+(\w*(?:é|ée|és|ées)|né|née|nés|nées|mort|morte|"
                        r"fait|faite|écrit|écrite|peint|peinte|construit|construite|mis|mise|pris|prise|venu|venue|"
                        r"devenu|devenue|parti|partie|sorti|sortie|connu|connue|élu|élue|descendu|descendue|apparu|"
                        r"apparue)\b", re.I)
TAKES_ETRE = re.compile(rf"^(?:{ETRE_VERBS})$", re.I)
FR = re.compile(r"[àâçéèêëîïôûù]|\b(?:où|quand|quel|quelle|qui|est|sont|était|de|du|la|le)\b", re.I)
MADE = "Victor Hugo"


def shape(text: str, name: str | None) -> str:
    t = text.replace(name, "{S}") if name and name in text else text
    return re.sub(r"\s+", " ", t).strip()


def reader(forms, text: str, rel: str, rec: dict | None = None) -> dict:
    """The tense as the stage's time check reads it (`ask_memory._time_check`): the form it parses to, else the
    auxiliary, the turn's placed names taken out first (`place_subject.unnamed`); a date asked as a noun asks none."""
    from cubbyllm.reasoning import place_subject
    from cubbyllm.reasoning.question_forms import noun_tense, tense_of
    pl = (rec or {}).get("placed") or {}
    place_subject.LAST.clear()
    if pl.get("turn_placements"):
        place_subject.LAST.update(placed=pl.get("placed") or [], how=pl.get("how") or "", question=text)
    p = forms.parse(text)
    t = p[2] if p else tense_of(text)
    kind = forms.aspect(rel)
    if p is None and kind == "event":
        t = noun_tense(text, rel, t)
    place_subject.LAST.clear()
    return {"parsed": p is not None, "tense": t, "kind": kind}


def check(tense, value: str) -> str | None:
    from cubbyllm.reasoning.question_forms import time_check
    return time_check("event", tense, None, {}, value, time.localtime().tm_year)


def outcome(set_id: str, q: dict, rec: dict | None, names) -> str:
    from counts_0157 import verdict
    from loop_wrongs_0150_score import value_right
    if rec is None:
        return "no read"
    if rec.get("answer") is None:
        why = (rec.get("refused") or {}).get("why") if rec.get("reason") == "time_mismatch" else None
        return f"refused {rec.get('reason')}" + (f" ({why})" if why else "")
    if set_id == "0155":
        return "right" if value_right(rec["answer"], q["truth"]) else "another value"
    return verdict(SCORER.get(set_id, set_id), q, rec, names)[0]


def rows_of(set_id: str) -> tuple[dict, dict]:
    p = LOGS / f"{READ[set_id]}_2026-12-25.jsonl"
    p = p if p.exists() else LOGS / f"{READ[set_id]}_2026-12-24.jsonl"
    rows = {d["id"]: d["rec"] for d in map(json.loads, p.open(encoding="utf-8"))}
    hp = p.with_suffix(".history.jsonl")
    hist = {h["question"]: h for h in map(json.loads, hp.open(encoding="utf-8"))} if hp.exists() else {}
    return rows, hist


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seat", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubbyllm.reasoning.everyday import EverydayForms
    from cubbyllm.reasoning.question_forms import Forms
    from cubbyllm.reasoning.statement_time import tense_fr
    from loop_wrongs_0150 import Store
    forms, ev, names = Forms(), EverydayForms(), Store().names
    seat = {r["id"]: r for r in json.loads(pathlib.Path(a.seat).read_text(encoding="utf-8"))["rows"]} if a.seat else {}
    A, B, C, D, E, F = collections.Counter(), [], [], collections.Counter(), collections.Counter(), collections.Counter()
    chef, W = collections.Counter(), collections.defaultdict(collections.Counter)
    for set_id, path in SETS.items():
        rows, hist = rows_of(set_id)
        for q in map(json.loads, open(expand(path), encoding="utf-8")):
            text, rec, rel = " ".join(q["text"].split()), rows.get(q["id"]), EVENT.get(q.get("pid"))
            lang = q.get("lang") or ("fr" if FR.search(text) else "en")
            pp = PARTICIPLE.search(text) if lang == "fr" else None
            if pp and not TAKES_ETRE.match(pp.group(2)):           # e: the present passive in the sets
                E[f"sets | {q.get('pid')} | {pp.group(0)} | reader {tense_fr(text)}"] += 1
            if set_id == "0155" and rec and rec.get("reason") == "unknown_relation" and "chef du gouvernement" in text:
                pr = rec.get("placed_relation") or {}
                chef[f"{q['cls']} | seat {rec.get('plan')} | placement {pr.get('case')}: run {pr.get('run')!r} -> "
                     f"{pr.get('pid')}, left {pr.get('left')}, before {pr.get('before')!r}"] += 1
            if not rel:
                continue
            tr = reader(forms, text, rel, rec)
            got = outcome(set_id, q, rec, names)
            arm = "stage" if set_id in STAGE_READ else "place flags, tier off"
            A[f"{set_id} ({arm}) | {lang} | {rel} | {shape(text, q.get('subj'))} | reader: {tr['tense']} | {got}"] += 1
            sh = shape(text, q.get("subj"))
            sh = sh if "{S}" in sh else re.sub(r"^(.*\b(?:of|de)) .*?(\s?\?)$", r"\1 {S}\2", sh)   # a name set apart
            W[f"{lang} | {sh} | reader: {tr['tense']}"][got.split(" (")[0]] += 1
            if lang == "fr" and pp and rel in ("date of birth", "date of death"):
                D[f"sets | {shape(text, q.get('subj'))}"] += 1
            if lang == "en" and tr["tense"] in ("present", "future"):
                F[f"sets | {set_id} | {shape(text, q.get('subj'))} | {got}"] += 1
            truth = (q.get("truth") or {}).get("date") or ((q.get("truth") or {}).get("names") or [None])[0]
            if set_id == "0155" and rec and rec.get("reason") == "time_mismatch":
                m = ev._match(text)
                B.append({"id": q["id"], "text": text, "reader": tr["tense"], "time_check_parses": tr["parsed"],
                          "everyday_form": m and m[3], "form_filed_under": m and m[2],
                          "render_takes_it": bool(m) and text in ev.render(m[1], m[0], m[2]),
                          "restated": (hist.get(text) or {}).get("restated"), "refused": rec.get("refused")})
            if set_id == "0158" and q["cls"] == "verb_after" and lang == "fr":
                pl = (rec or {}).get("placed") or {}
                t_true = reader(forms, text.replace(q["subj"], " "), rel)["tense"]
                C.append({"id": q["id"], "text": text, "placed": pl.get("placed"), "how": pl.get("how"),
                          "everyday_form": (ev._match(text) or [None] * 4)[3], "time_check_parses": tr["parsed"],
                          "reason": (rec or {}).get("reason"), "seat": (seat.get(q["id"]) or {}).get("raw"),
                          "seat_plan": (seat.get(q["id"]) or {}).get("plan"), "reader_with_the_true_name_out": t_true,
                          "time_check_with_a_plan": check(t_true, truth)})
    made_d = {}
    for t in (f"Quand est né {MADE} ?", f"Quand est née {MADE} ?", f"Quand est mort {MADE} ?",
              f"Quand {MADE} est-il né ?", f"Quand est décédé {MADE} ?", f"Quelle est la date de naissance de {MADE} ?",
              f"Quel est le lieu de naissance de {MADE} ?", f"Où est situé {MADE} ?"):
        rel = "date of death" if re.search(r"mort|décédé", t) else "place of birth" if "lieu" in t else \
            "location" if "situé" in t else "date of birth"
        m, tr = ev._match(t), reader(forms, t, rel)
        value = "1802-02-26" if rel.startswith("date") else "Besançon"
        made_d[t] = {"everyday_form": m and m[3], "filed_under": m and m[2], "reader": tr["tense"], "aspect": tr["kind"],
                     f"time_check_on_{value}": check(tr["tense"], value) if tr["kind"] == "event" else "a state: not this rule"}
    G, E_forms, F_forms = {}, [], []
    for rel, (kind, by) in sorted(ev.forms.items()):
        for tense, fs in by.items():
            for f in fs:
                lang = "fr" if FR.search(f.replace("{S}", "")) and not re.search(r"\b(is|was|did|the)\b", f) else "en"
                pp = PARTICIPLE.search(f) if lang == "fr" else None
                if pp and not TAKES_ETRE.match(pp.group(2)):
                    E_forms.append({"relation": rel, "kind": kind, "filed": tense, "form": f, "reader": tense_fr(f)})
                if rel in EVENT.values():
                    G.setdefault(rel, {}).setdefault(lang, {}).setdefault(tense, []).append(f)
                if forms.aspect(rel) == "event" and lang == "en":          # the time check's own aspect
                    tr = reader(forms, f.replace("{S}", MADE), rel)
                    if tr["tense"] in ("present", "future"):
                        F_forms.append({"relation": rel, "filed": tense, "form": f, "reader": tr["tense"],
                                        "time_check_dated": check(tr["tense"], "1802-02-26"),
                                        "time_check_undated": check(tr["tense"], "Besançon")})
    takes = {}
    for t in ("Où est né {S} ?", "Où est née {S} ?", "Où {S} est-il né ?", "Où {S} est-elle née ?", "Où est mort {S} ?",
              "Où {S} est-il mort ?", "Où est décédé {S} ?", "Quand est né {S} ?", "Quand {S} est-il né ?",
              "Quel était le lieu de naissance de {S} ?", "Quelle était la date de naissance de {S} ?",
              "Quel est le lieu de naissance de {S} ?", "Où est-ce que {S} est né ?", "Où {S} est né ?"):
        m = ev._match(t.replace("{S}", MADE))
        takes[t] = {"everyday": m and {"relation": m[1], "filed": m[2], "form": m[3]},
                    "time_check_forms": forms.parse(t.replace("{S}", MADE)) is not None}
    from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
    props = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))["properties"] if PROPERTY_TABLE.exists() else {}
    table = {pid: {"label": props.get(pid, {}).get("label"), "aliases_fr": props.get(pid, {}).get("aliases", {}).get("fr")}
             for pid in ("P6", "P5054")}
    out = {"reads": {k: READ[k] for k in SETS}, "a_by_wording": {k: dict(v) for k, v in sorted(W.items())},
           "a_events": dict(sorted(A.items())), "b_time_mismatch": B,
           "c_verb_after_fr": C, "d_sets": dict(D), "d_made": made_d, "e_sets": dict(E), "e_forms": E_forms,
           "f_sets": dict(F), "f_forms": F_forms, "g_forms": G, "g_takes": takes,
           "item2_chef_du_gouvernement": dict(sorted(chef.items())), "item2_property_table": table}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"== a: {sum(A.values())} event questions, by wording (all sets)")
    for k, c in out["a_by_wording"].items():
        print(f"  {sum(c.values()):4d}  {k}  {c}")
    for k in ("d_sets", "e_sets", "f_sets", "item2_chef_du_gouvernement"):
        print(f"== {k}: {sum(out[k].values())}")
        for x, n in out[k].items():
            print(f"  {n:4d}  {x}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
