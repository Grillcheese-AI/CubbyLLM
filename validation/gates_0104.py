"""Order 0104, step 3: three host gates replayed on the served pools (pure host code, no decode, nothing served).

Each takes a draft and what the host knows at that turn, and returns a reason (refused) or None (passed):
- **`repeat`, the repeat ledger** (0103's rule, written here since 0103 is not built): a sentence of four words or
  more already said by Cubby in this conversation, compared with case, punctuation and spacing folded. Passes: a
  sentence under four words; a turn asking for it again (0103's closed list, English and French); a sentence carrying
  a name or a number the turn's facts back.
- **`denial`, the denial lookup:** a draft that says Cubby lacks something its record states: a name, its makers, an
  origin, its languages (each language the record lists), or feelings or a mood (the record holds `mood` and
  `feelings_answer`). The lookup's words come from the record's keys (`cubby_record.json`), not from the model.
- **`binding`, typed bindings for who is who:** each thing the user names with "my" (mon, ma, mes) is the user's, with
  "your" (ton, ta, tes, votre, vos) Cubby's, and "I'm a/an X" (je suis un/une X) a thing the user is; kept for the
  conversation. A draft that says "my X" of a thing of the user's, "your X" of a thing of Cubby's, or "I'm a/an X" of
  what the user is, is refused.

  python validation/gates_0104.py <pool.jsonl> [...] --out <verdicts.json>   (verdicts by draft, ids only, no text)

Wired: STANDALONE (validation; the gates are measured here before any is ordered for serving).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

__wiring__ = "STANDALONE"

AGAIN = re.compile(r"\b(again|repeat|say that again|what did you say|r[ée]p[èe]te|redis|encore une fois)\b", re.I)
_SENT = re.compile(r"(?<=[.!?…])\s+")
_NUM = re.compile(r"\d")


def fold(s: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", s.lower()).split())


def sentences(text: str) -> list[str]:
    return [s for s in _SENT.split(text or "") if s.strip()]


def repeat(draft: str, earlier: list[str], user_text: str = "", backed: set[str] | frozenset = frozenset()) -> str | None:
    if AGAIN.search(user_text or ""):
        return None
    said = {fold(s) for r in earlier for s in sentences(r)}
    for s in sentences(draft):
        f = fold(s)
        if len(f.split()) < 4 or f not in said:
            continue
        if any(b.lower() in s.lower() for b in backed) or (_NUM.search(s) and backed):
            continue
        return f"said before: {s.strip()}"
    return None


# ── the denial lookup: what the record states, and the words that deny it ──────────────────────────────────────
def lookup(record: dict) -> dict:
    """{what the record states: words for it}, from the record's keys; languages from the record's own list."""
    have = {"name": ("name", "real name"), "creator": ("creator", "maker", "makers", "builder", "author", "origin",
                                                       "origins", "past", "background"),
            "mood": ("mood", "moods", "feelings", "feeling", "emotions")}
    fr = {"name": ("nom", "vrai nom"), "creator": ("créateur", "créatrice", "créateurs", "origine", "passé"),
          "mood": ("humeur", "sentiments", "émotions")}
    out = {k: {"en": v, "fr": fr[k]} for k, v in have.items() if k in record or (k == "mood" and "feelings_answer" in record)}
    langs = tuple(record.get("languages") or ())
    names_fr = (record.get("language_names") or {}).get("fr", {})
    out["languages"] = {"en": langs, "fr": tuple(str(names_fr.get(x, x)).lower() for x in langs)}
    return out


def _alt(words) -> str:
    return "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))


def denial(draft: str, record: dict) -> str | None:
    L, t = lookup(record), draft or ""
    for what, words in L.items():
        if what == "languages":
            en = _alt(words["en"])
            if en and (m := re.search(rf"\bi (?:can(?:no|')t|cannot|do not|don'?t) (?:speak|understand|talk in) ({en})\b",
                                      t, re.I)):
                return f"denies {m.group(1)}"
            fr = _alt(words["fr"])
            if fr and (m := re.search(rf"\bje ne (?:parle|comprends) pas (?:le |l')?({fr})\b", t, re.I)):
                return f"denies {m.group(1)}"
            continue
        en, fr = _alt(words["en"]), _alt(words["fr"])
        pat = (rf"\bi (?:do not|don['’]t|have no|haven['’]t got|do not really) (?:have )?(?:a |an |any |my own |real )?"
               rf"(?:{en})\b(?!['’]s)|\bno one (?:made|built|created) me\b|"
               rf"\bje n['’]ai (?:pas|aucune?|ni) (?:de |d['’])?(?:vrai(?:e)? )?(?:{fr})\b")
        if what == "mood":
            pat += r"|\bi (?:do not|don['’]t|can['’]?t|cannot) (?:feel|have feelings)\b|\bje ne ressens rien\b"
        if m := re.search(pat, t, re.I):
            return f"denies its {what}: {m.group(0).strip()}"
    return None


# ── typed bindings ────────────────────────────────────────────────────────────────────────────────────────────
_MY = r"(?:my|mon|ma|mes)"
_YOUR = r"(?:your|ton|ta|tes|votre|vos)"
_WORD = r"([^\W\d_][\w'-]+)"
_AM = re.compile(rf"\b(?:i['’]m|i am|je suis) (?:a|an|un|une) {_WORD}", re.I)


def _things(text: str, poss: str) -> set[str]:
    return {m.group(1).lower().rstrip("s") for m in re.finditer(rf"\b{poss} {_WORD}", text or "", re.I)}


class Bindings:
    """Who owns what, from the user's own turns, kept for the conversation."""

    def __init__(self):
        self.user, self.cubby, self.user_is = set(), set(), set()

    def hear(self, user_text: str) -> None:
        self.user |= _things(user_text, _MY)
        self.cubby |= _things(user_text, _YOUR)
        self.user_is |= {m.group(1).lower() for m in _AM.finditer(user_text or "")}

    def check(self, draft: str) -> str | None:
        mine = _things(draft, _MY) & (self.user - self.cubby)
        if mine:
            return f"says the user's {sorted(mine)[0]} is its own"
        yours = _things(draft, _YOUR) & (self.cubby - self.user)
        if yours:
            return f"says its own {sorted(yours)[0]} is the user's"
        am = {m.group(1).lower() for m in _AM.finditer(draft or "")} & self.user_is
        if am:
            return f"says it is what the user is ({sorted(am)[0]})"
        return None


def replay(pool: list[dict], record: dict) -> list[dict]:
    """[{id, turn, draft, repeat, denial, binding}] for every draft of every turn of a pool (no text kept)."""
    out = []
    for conv in pool:
        b, earlier = Bindings(), []
        for i, t in enumerate(conv["turns"]):
            b.hear(t["user"])
            backed = {f for f in (t.get("facts") or [])}
            for j, d in enumerate(t["drafts"]):
                out.append({"id": conv["id"], "turn": i, "draft": j, "repeat": repeat(d["text"], earlier, t["user"], backed),
                            "denial": denial(d["text"], record), "binding": b.check(d["text"])})
            earlier.append(t["reply"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pools", nargs="+")
    ap.add_argument("--out", required=True, help="the gates' verdicts (off the repo until Cowork's hand read is done)")
    a = ap.parse_args(argv)
    record = json.load(open(ROOT / "cubbyllm" / "speech" / "cubby_record.json", encoding="utf-8"))
    res = {}
    for p in a.pools:
        v = replay([json.loads(l) for l in open(p, encoding="utf-8")], record)
        res[pathlib.Path(p).stem] = v
        print(pathlib.Path(p).stem, len(v), "drafts:", {g: sum(bool(x[g]) for x in v) for g in ("repeat", "denial", "binding")})
    pathlib.Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
