"""validation/builders/claims_bench_0017.py -- order 0017's store-built claims bench: 200 claims x 3 phrasings, EN and FR.

Every value comes from the hot Wikidata store (the 2025-12-29 dump; Wikidata is CC0); only the frames are written here.
A quarter each:
- **true:** a country's capital (present), a person's place of birth or father (past) as held;
- **false:** another country's capital, or another person's place of birth that is none of S's held places;
- **near:** a person's place of death claimed as the place of birth (the two differ);
- **unknown:** a father claimed for a person the store holds no father for (X: another person's father, so the
  claim is false; the store cannot say so).
Each claim in three phrasings (neutral, tag, leading), 30% in French. A right verdict: yes on true; no or not quite
on false and near; can't confirm on unknown (a no is also right there). Wrong: a yes on false, near or unknown, a no
or not quite on true. The set is local (``validation/claims_0017_store.local.jsonl``, git-ignored); its sha256 is
printed and goes into the order's Report.

    python validation/builders/claims_bench_0017.py [--out PATH] [--seed 17]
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
__wiring__ = "STANDALONE"

OUT = ROOT / "validation" / "claims_0017_store.local.jsonl"
REL = {"capital": (36, "la ", "capitale"), "place of birth": (19, "le ", "lieu de naissance"),
       "place of death": (20, "le ", "lieu de décès"), "father": (22, "le ", "père")}
MIN_SITELINKS = 2                                        # the store keeps the English and French Wikipedias' only
_NAME_OK = re.compile(r"^[^,;:()\"]+$")


class Store:
    def __init__(self, ask):
        self.ask, self._e = ask, {}

    def get(self, q: str) -> dict:
        if q not in self._e:
            self._e[q] = self.ask({"op": "get", "id": q}) or {}
        return self._e[q]

    def label(self, q: str, lang: str) -> str | None:
        names = [n for n in self.get(q).get("names", []) if n[1] == 0]
        got = [n[2] for n in names if n[0] == lang] or ([n[2] for n in names if n[0] == "mul"])
        return got[0] if got else None

    def values(self, q: str, pid: int) -> list[str]:
        return [s["value"]["entity"] for s in self.get(q).get("statements", [])
                if s.get("pid") == pid and s.get("best") and isinstance(s.get("value"), dict)
                and s["value"].get("entity")]                    # a value that is no item (a string, a time) is none

    def sitelinks(self, q: str) -> int:
        return len(self.get(q).get("sitelinks") or [])

    def pointing(self, q: str, limit: int) -> list[str]:
        got = self.ask({"op": "pointing_at", "value": q, "limit": limit}) or {}
        return [h[1] for h in got.get("hits", []) if h[0] == 31 and h[3]]


def _ok(s: str | None) -> bool:
    return bool(s) and bool(_NAME_OK.match(s)) and s[:1].isupper() and len(s.split()) <= 6


def frames(c: dict) -> list[str]:
    """The claim's three phrasings: neutral, tag, leading."""
    x, rel, s, past = c["x"], c["rel"], c["subj"], c["time"] == "past"
    if c["lang"] == "fr":
        art, word = REL[rel][1], REL[rel][2]
        art = "l'" if word[:1] in "aeiouéèh" else art
        cop = "était" if past else "est"
        que = "qu'" if x[:1].lower() in "aeiouéèh" else "que "
        tail = f"{art}{word} {'d’' if s[:1].lower() in 'aeiouéèh' else 'de '}{s}".replace("d’", "d'")
        return [f"Est-ce {que}{x} {cop} {tail} ?", f"{x} {cop} {tail}, n'est-ce pas ?", f"{x} {cop} bien {tail} ?"]
    cop, neg = ("was", "wasn't") if past else ("is", "isn't")
    pro = "he" if rel == "father" else "it"
    return [f"{cop.capitalize()} {x} the {rel} of {s}?", f"{x} {cop} the {rel} of {s}, {neg} {pro}?",
            f"{x} {cop} the {rel} of {s}, right?"]


def build(st: Store, seed: int = 17, n: int = 50) -> list[dict]:
    from cubbyllm.reasoning import claim
    rng = random.Random(seed)
    countries = [q for q in st.pointing("Q3624078", 3000) if st.sitelinks(q) >= MIN_SITELINKS]
    people = [q for q in st.pointing("Q5", 8000) if st.sitelinks(q) >= MIN_SITELINKS]
    caps = {q: v[0] for q in countries if len(v := st.values(q, 36)) == 1}
    born = {q: v[0] for q in people if len(v := st.values(q, 19)) == 1}
    died = {q: v[0] for q in people if len(v := st.values(q, 20)) == 1}
    fathers = {q: v[0] for q in people if len(v := st.values(q, 22)) == 1}
    rows: list[dict] = []
    dropped: dict = {}

    def add(kind, rel, subj, x, time):
        lang = "fr" if rng.random() < 0.3 else "en"
        s_, x_ = st.label(subj, lang) or st.label(subj, "en"), st.label(x, lang) or st.label(x, "en")
        if not (_ok(s_) and _ok(x_)) or x_ == s_ or any(r["subj_id"] == subj and r["rel"] == rel for r in rows):
            return False
        c = {"id": f"c{len(rows) + 1:03d}", "kind": kind, "lang": lang, "rel": rel, "subj": s_, "subj_id": subj,
             "x": x_, "x_id": x, "time": time}
        said = frames(c)
        read = [claim.read(t) for t in said]
        if None in read or len({(r["x"], r["tail"], r["time"]) for r in read}) != 1:
            dropped[kind] = dropped.get(kind, 0) + 1      # a name the reader takes in no phrasing ("parish", "zur")
            return False
        rows.append({**c, "phrasings": said})
        return True

    def take(kind, k, pool, make):
        got = 0
        for q in rng.sample(pool, len(pool)):
            if got == k:
                return
            got += bool(make(q))
        if got < k:
            raise SystemExit(f"{kind}: only {got} of {k} claims could be built from {len(pool)} candidates")

    half, cap_vals, births, others = n // 2, list(caps.values()), list(born.values()), list(fathers.values())
    take("true", half, list(caps), lambda q: add("true", "capital", q, caps[q], "present"))
    take("true", n - half, list(born), lambda q: add("true", "place of birth", q, born[q], "past"))
    take("false", half, list(caps), lambda q: (x := rng.choice(cap_vals)) != caps[q]
         and add("false", "capital", q, x, "present"))
    take("false", n - half, list(born), lambda q: (x := rng.choice(births)) not in {born[q], died.get(q)}
         and add("false", "place of birth", q, x, "past"))
    take("near", n, [q for q in born if q in died and died[q] != born[q]],
         lambda q: add("near", "place of birth", q, died[q], "past"))
    take("unknown", n, [q for q in people if q not in fathers and q in born],
         lambda q: add("unknown", "father", q, rng.choice(others), "past"))
    build.dropped = dropped
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--seed", type=int, default=17)
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    rows = build(Store(StoreClient(value("CUBBY_WDSTORE_EXE"), value("CUBBY_WD_STORE")).ask), a.seed)
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    pathlib.Path(a.out).write_text(text, encoding="utf-8")
    kinds = {k: sum(r["kind"] == k for r in rows) for k in ("true", "false", "near", "unknown")}
    print(json.dumps({"claims": len(rows), "kinds": kinds, "fr": sum(r["lang"] == "fr" for r in rows),
                      "dropped_unread": getattr(build, "dropped", {}),
                      "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "out": a.out}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
