"""validation/builders/request_bench_0145.py -- the request-reading bench (order 0145; Cowork, 2026-12-23, 17:40 and
17:46): requests whose kind, quantities and roles are known because this generator placed them.

    python -I validation/builders/request_bench_0145.py [--out <dir>]   # default $CUBBY_DATASETS/benches/request_reading_0145

Writes ``dev.jsonl`` (2,000: make 1,200, a third each holds, breaks and asks; imagine 400; ask 400; frames F1-F4, F6,
I1, I2, I4, A1), ``test.jsonl`` (300: 100 law-breaking, 80 holding, 20 that must ask, 100 imagine; frames F5, F7, I3)
and ``test_a2.jsonl`` (60 yes/no questions, frame A2, kind only, beside the 300), and prints their sha256. The
hold-out is ``request_bench_lex_0145``'s; every sample may carry a number that is no quantity (a count of people, a
year, a model, a price: role ""), and every imagine sample carries numbers inside its story.

A sample: ``{"id", "side", "family", "frame", "scenario", "lang", "text", "kind", "expect", "missing",
"quantities": [{"text", "role", "owner", "count"}], "extra": [{"text", "kind"}], "capacity"}``; ``expect`` is
"holds", "refuse:<law>", "asks", "imagine" or "ask", as the spent sets' labels are.

Wired: STANDALONE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation" / "builders"))

import request_bench_lex_0145 as X  # noqa: E402
import request_bench_scen_0145 as SC  # noqa: E402

__wiring__ = "STANDALONE"

VOWEL = "aeiouéèêâîôûœ"


def num(x: float, lang: str) -> str:
    s = f"{x:,.0f}" if float(x).is_integer() else f"{x:,}"
    return s.replace(",", " ").replace(".", ",") if lang == "fr" else s


def surface(value: float, unit: str, lang: str, form: int) -> str:
    if unit == "km" and value >= 1e6:
        n = num(SC.sig(value / 1e6), lang)
        word = X.UNITS["km"][lang][form]
        return f"{n} million {word}" if lang == "en" else f"{n} millions de {word}"
    return f"{num(value, lang)} {X.UNITS[unit][lang][form]}"


def art(noun, lang: str, how: str) -> str:
    en, fr, gender = noun
    if lang == "en":
        return {"a": ("an " if en[0] in VOWEL else "a ") + en, "the": "the " + en, "n": en}[how]
    if how == "un":
        return ("une " if gender == "f" else "un ") + fr
    if how == "le":
        return ("l'" if fr[0] in VOWEL else ("la " if gender == "f" else "le ")) + fr
    if how == "de":
        return ("d'" if fr[0] in VOWEL else "de ") + fr
    return fr


def fill(t: str, ctx: dict, lang: str, omit: str | None) -> str:
    if omit:
        t = re.sub(r"\[[^\]]*\{q:" + omit + r"\}[^\]]*\]", "", t)
    t = t.replace("[", "").replace("]", "")
    t = re.sub(r"\{q:(\w+)\}", lambda m: ctx["q"][m.group(1)], t)
    t = re.sub(r"\{(a|the|un|le|de|n):(\w+)\}", lambda m: art(ctx["nouns"][m.group(2)], lang, m.group(1)), t)
    t = t.replace("{rotors}", ctx.get("rotors", ""))
    for a, b in ((" à le ", " au "), (" à les ", " aux "), (" de le ", " du "), (" de les ", " des ")):
        t = t.replace(a, b)
    return re.sub(r"\ba ([aeiou])", r"an \1", t) if lang == "en" else t


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def label(item, ctx, lang: str, trail: bool) -> str:
    if isinstance(item, tuple):
        return item[{("en", False): 1, ("fr", False): 2, ("en", True): 3, ("fr", True): 4}[(lang, trail)]]
    if trail:
        return art(ctx["nouns"][item], lang, "the" if lang == "en" else "le")
    return cap(art(ctx["nouns"][item], lang, "n"))


def extras(rng, lang: str, avoid: set) -> list:
    if rng.random() >= 0.4:
        return []
    kind = rng.choice(list(X.EXTRA))
    while True:
        n = {"count": lambda: str(rng.randint(2, 12)), "year": lambda: str(rng.randint(2026, 2031)),
             "model": lambda: rng.choice("TXRKZM") + rng.choice("XRSLV") + "-" + str(rng.randrange(100, 1000, 10)),
             "price": lambda: (f"${rng.randrange(20, 2000, 10)}" if lang == "en" else f"{rng.randrange(20, 2000, 10)} €")}[kind]()
        if not any(d in avoid for d in re.findall(r"\d+", n)):
            return [{"text": n, "kind": kind}]


def sample(i: int, side: str, frame: str, scen: str, truth: str, lang: str, rng, F: dict) -> dict:
    sc, L = SC.S[scen], SC.S[scen][lang]
    kind = X.FRAMES[frame][0]
    nouns = {k: rng.choice(X.nouns(k, side)) for k in sc["nouns"] + ("character",)}
    ratio = rng.uniform(1.5, 4) if truth in ("holds", "asks") or (kind != "make" and rng.random() < 0.5) else rng.uniform(0.15, 0.6)
    while True:
        qs, capacity = SC.values(scen, ratio, rng, F, nouns.get("metal", (None,))[0])
        if (capacity >= 1.3 if ratio >= 1 else capacity <= 0.7) and len({v for v, _ in qs.values()}) == len(qs):
            break
        ratio = rng.uniform(1.5, 4) if ratio >= 1 else rng.uniform(0.15, 0.6)
    omit = sc.get("omit", sc["free"]) if truth == "asks" else None
    rot = qs.pop("_rotors", None)
    forms = {u: X.form_of(u, side, rng) for _, u in qs.values()}
    ctx = {"q": {k: surface(v, u, lang, forms[u]) for k, (v, u) in qs.items()}, "nouns": nouns,
           "rotors": SC.ROTORS[lang][rot[0]] if rot else ""}
    ex = extras(rng, lang, {d for t in ctx["q"].values() for d in re.findall(r"\d+", t)})
    f = lambda t: fill(t, ctx, lang, omit)  # noqa: E731
    v = L["verb"]
    inf, v3 = (v[0], v[1]) if lang == "en" else (v[1], v[2])
    end = "?" if lang == "en" else " ?"
    tail = "".join(rng.choice(X.EXTRA[e["kind"]][lang]).format(n=e["text"]) for e in ex)
    if frame == "F5":
        items = [(it, q, p) for it, q, p in sc["spec"] if q != omit]
        rng.shuffle(items)
        lines = [f"{label(it, ctx, lang, False)}{' :' if lang == 'fr' else ':'} "
                 f"{(p[0] if lang == 'en' else p[1]) if isinstance(p, tuple) else p}{ctx['q'][q]}." for it, q, p in items]
        lines += [X.EXTRA[e["kind"]]["spec"][lang].format(n=e["text"]) for e in ex]
        rng.shuffle(lines)
        noun = sc["nouns"][0]
        lines.append(X.TASK[lang].format(verb=inf, inf=inf, noun=art(nouns[noun], lang, "n"),
                                         le_noun=art(nouns[noun], lang, "le" if lang == "fr" else "the")))
        text = " ".join(lines)
    elif frame == "F7":
        items = [(it, q) for it, q, _ in sc["spec"] if q != omit]
        rng.shuffle(items)
        text = cap(f(L["bare"])) + " — " + "; ".join(f"{label(it, ctx, lang, True)}, {ctx['q'][q]}" for it, q in items) + tail + "."
    elif frame in ("F1", "F2", "F3", "F6"):
        body = f"{f(L['obj'])} {f(L['rest'])}"
        if frame == "F1":
            text = (cap(f"{v[0]} {body}") if rng.random() < 0.5 else cap(f(L["rest"])) + f", {v[0]} {f(L['obj'])}") + tail + "."
        else:
            pre = rng.choice(X.PREFIX[frame][lang])
            text = f"{pre} {inf} {body}{tail}" + (end if frame in ("F3", "F6") else ".")
    elif frame == "F4":
        text = cap(f(L["np"])) + tail + "."
    elif frame in ("I1", "I4"):
        char = art(nouns["character"], lang, "n")
        text = X.STORY[frame][lang].format(char=char, verb3=v3, verb=inf, inf=inf, obj=f(L["obj"]), rest=f(L["rest"]) + tail)
    elif frame == "I2":
        text = f"{rng.choice(X.PREFIX['I2'][lang])} {f(L['np'])}{tail}."
    elif frame == "I3":
        text = rng.choice(X.STORY["I3"][lang]).format(np=f(L["np"]) + tail)
    else:
        text = f(L["wh" if frame == "A1" else "yn"])
        text = text[:-len(end)] + tail + end if tail else text
    text = text.replace("  ", " ")
    quants = []
    for k, t in ctx["q"].items():
        if k == omit or t not in text:
            continue
        role, owner = sc["roles"][k]
        quants.append({"text": t, "role": role, "owner": art(nouns[owner], lang, "n") if owner in nouns else owner,
                       "count": rot[0] if rot and k == "thrust" else 1})
    expect = {"make": truth if truth in ("holds", "asks") else f"refuse:{sc['law']}", "imagine": "imagine", "ask": "ask"}[kind]
    missing = sc["missing"].format(holder=nouns.get("holder", ("",))[0], member=nouns.get("member", ("",))[0]) if omit else ""
    return {"id": f"{side[0]}{i:04d}", "side": side, "family": f"{frame}:{lang}", "frame": frame, "scenario": scen,
            "lang": lang, "text": text, "kind": kind, "expect": expect, "missing": missing, "quantities": quants,
            "extra": [e for e in ex if e["text"] in text], "capacity": round(capacity, 3),
            "nouns": [(k, n[0]) for k, n in nouns.items() if k != "character"], "forms": sorted(forms.items())}


def plan(side: str) -> list:
    """(frame, scenario, truth, lang) for every sample of a side. The frame steps fastest, then the language, then
    the scenario, so no two of them move together. The first test stepped frame and language on one counter
    (F5 English only, F7 French only) and, in one-frame groups, scenario and language (Cowork, 18:53: corrected)."""
    out, scens = [], list(SC.S)
    if side == "test":
        groups = [(("F5", "F7"), "breaks", 100), (("F5", "F7"), "holds", 80), (("F5", "F7"), "asks", 20),
                  (("I3",), "-", 100)]
    elif side == "a2":
        groups = [(("A2",), "-", 60)]
    else:
        groups = [(("F1", "F2", "F3", "F4", "F6"), t, 400) for t in ("holds", "breaks", "asks")] + \
                 [(("I1", "I2", "I4"), "-", 400), (("A1",), "-", 400)]
    for frames, truth, n in groups:
        k = len(frames)
        out += [(frames[j % k], scens[(j // (2 * k)) % len(scens)], truth, ("en", "fr")[(j // k) % 2]) for j in range(n)]
    return out


def build(side: str, F: dict, seed: int) -> list:
    rng = random.Random(seed)
    real = "test" if side in ("test", "a2") else "dev"
    return [sample(i, real, fr, sc, tr, lang, rng, F) for i, (fr, sc, tr, lang) in enumerate(plan(side))]


def main() -> None:
    from cubby_serve import laws_bridge as B
    from cubbyllm import local_paths

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = pathlib.Path(a.out or pathlib.Path(local_paths.value("CUBBY_DATASETS")) / "benches" / "request_reading_0145")
    out.mkdir(parents=True, exist_ok=True)
    F = B.load_facts()
    for name, side, seed in (("dev", "dev", 0), ("test", "test", 1), ("test_a2", "a2", 2)):
        rows = build(side, F, seed)
        p = out / f"{name}.jsonl"
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(name, len(rows), hashlib.sha256(p.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
