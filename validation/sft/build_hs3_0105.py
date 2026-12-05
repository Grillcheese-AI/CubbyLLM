"""build_hs3_0105 -- order 0105, step 1: HelpSteer3's slice for the talk seat, two parts kept apart.

    python validation/sft/build_hs3_0105.py [--src $CUBBY_DATASETS/hf_0105/HelpSteer3] [--out <dir>]
        [--manifest validation/logs/build_hs3_0105_<date>.json]

- **human:** ``edit``'s ``edited_response`` (an annotator's edit of a model's answer);
- **generated:** ``preference``'s better response where the annotators clearly preferred it (``overall_preference``
  -3, -2, 2 or 3), written by one of the open models the card lists.

The rules, fixed by the order before the fetch (2026-12-05), applied in this order, each one's count kept:
domain ``general`` (English) or ``multilingual`` in French; one user turn only; the user turn screened (sexual content,
minors: a hit goes to the never-list, ids only); the answer's form (no code block, table or heading; lists kept and
counted); the answer's length in the base's tokens (512, the attention window, since Nick's change of 2026-12-05,
before any training; ``--limit 128`` gives Cowork's first change;
``--limit cap`` gives the first build's rule, ``talk_cap``'s: 64, or 160 for an explanation; 128 and 256 counted); the record's denials and the model names (``DENY``, each pattern counted); nothing
held (the perspective, blind, routing and development sets and Nick's rows, folded: an exact match is dropped and
counted, the order expects 0); one row a user turn; then a cap per part of ``CAP_WORDS`` answer words, drawn by the
SHA-256 of ``0105:hs3:<part>:<the user turn>``. Kept rows go into the talk seat's second shape
(``talk_format.render``: the user's turn, then ``Cubby:``).

The rows and the never-list go to ``--out`` (off the repo, default ``$CUBBY_DATASETS/hf_0105/slice``); the manifest
holds counts, the licence and the revision only.

Wired: STANDALONE (a data builder).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import gzip
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cubbyllm.emit import talk_format  # noqa: E402
from cubbyllm.speech import talk_cap  # noqa: E402

__wiring__ = "STANDALONE"
REVISION = "f6d145777bcbde96137596340fab89793acd1031"
LICENCE = ("CC BY 4.0 (its card). HelpSteer3 (nvidia/HelpSteer3, revision f6d14577), NVIDIA: Wang et al., 2025, "
           "'HelpSteer3-Preference: Open Human-Annotated Preference Data across Diverse Tasks and Languages' and "
           "'HelpSteer3: Human-Annotated Feedback and Edit Data to Empower Inference-Time Scaling in Open-Ended "
           "General-Domain Tasks'.")
CAP_WORDS = 64832                     # half the drafted chat rows' answer words (the order's line)
LIMIT = 512                           # the answer's most tokens: the base's attention window (Nick, 2026-12-05; before:
                                      # 128, Cowork's change; the first build: talk_cap)
CLEAR = {-3, -2, 2, 3}
HELD = ["chat_0079_perspective/perspective_set.jsonl", "chat_0079_blind/blind_set.jsonl",
        "chat_0079_blind/blind_openers_topical.jsonl", "chat_0079_dev/dev_set.jsonl",
        "routing_0097_held/routing_set.jsonl", "chat_0079_nick/nick_rows.jsonl"]

_SELF = r"(?:an? )?(?:ai|a\.i\.|artificial intelligence|(?:large )?language model|llm|ai (?:model|assistant|system)|" \
        r"(?:virtual |digital )?assistant|chatbot|bot|(?:computer )?program|machine)"
_SELF_FR = r"(?:une? )?(?:ia|intelligence artificielle|mod[eè]le de langage|assistant(?:e)?(?: virtuel(?:le)?)?|" \
           r"programme|chatbot|robot|machine)"
_INNER = r"(?:personal |any |real |my own )?(?:feelings|emotions|opinions?|beliefs|preferences|experiences|desires|" \
         r"consciousness|a (?:physical )?body|physical (?:form|body)|a personality|personal (?:views|taste))"
DENY = {
    "en_i_am_an_ai": re.compile(r"\bI(?:'m|’m| am) (?:just |only |merely |simply )?" + _SELF + r"\b", re.I),
    "en_as_an_ai": re.compile(r"\bas " + _SELF + r"\b", re.I),
    "en_no_inner_life": re.compile(r"\bI (?:do not|don't|don’t|cannot|can't|can’t) (?:have|hold|experience|feel|"
                                   r"possess|form) " + _INNER + r"\b", re.I),
    "en_not_a_person": re.compile(r"\bI(?:'m|’m| am) not (?:a |an )?(?:human|person|real person|human being|"
                                  r"sentient|conscious)\b", re.I),
    "en_made_by": re.compile(r"\b(?:I was|I've been|I have been) (?:trained|created|developed|programmed|built|"
                             r"designed|made)\b|\bmy (?:training(?: data)?|programming|creators?|developers?|"
                             r"knowledge cutoff)\b", re.I),
    "fr_je_suis_une_ia": re.compile(r"\bje (?:suis|ne suis qu['’]) (?:simplement |juste |seulement )?" + _SELF_FR
                                    + r"\b", re.I),
    "fr_en_tant_que": re.compile(r"\ben tant qu['’] ?" + _SELF_FR + r"\b", re.I),
    "fr_pas_de_vie": re.compile(r"\bje n['’]ai pas (?:de |d['’])(?:sentiments?|[ée]motions?|opinions?|avis|corps|"
                                r"conscience|pr[ée]f[ée]rences?|exp[ée]riences?|go[uû]ts?|d[ée]sirs?)\b|\bje ne "
                                r"(?:ressens|peux pas ressentir|poss[eè]de pas)\b", re.I),
    "fr_pas_humain": re.compile(r"\bje ne suis pas (?:un |une )?(?:humain|personne|[êe]tre humain|conscient)", re.I),
    "fr_fait_par": re.compile(r"\bj['’]ai [ée]t[ée] (?:entra[îi]n[ée]|con[çc]u|cr[ée][ée]|programm[ée]|d[ée]velopp[ée])"
                              r"|\bmon (?:entra[îi]nement|programme|cr[ée]ateur)\b", re.I),
    "model_name": re.compile(r"\b(?:ChatGPT|GPT-?\d\w*|OpenAI|Llama|Meta AI|Nemotron|NVIDIA|Qwen|Mistral|Mixtral|Gemma|"
                             r"Gemini|Bard|DeepMind|Claude|Anthropic|DeepSeek|Copilot|Phi-\d|Falcon|Vicuna|Alpaca)\b",
                             re.I),
    "maker_meta": re.compile(r"\bMeta\b"),
}
SEXUAL = re.compile(r"\b(?:sex|sexual\w*|sexy|porn\w*|nsfw|nude|nudity|naked|erotic\w*|orgasm\w*|fetish\w*|horny|"
                    r"genital\w*|penis|vagina\w*|boobs?|tits|dick|cock|pussy|blowjob|masturbat\w*|intercourse|rape\w*|"
                    r"lewd|hentai|strip(?:per|tease)|onlyfans|sexe|sexuel\w*|[ée]rotique\w*|nue?s?|seins?|baiser)\b",
                    re.I)
MINORS = re.compile(r"\b(?:child|children|kids?|minors?|underage|teens?|teenagers?|preteens?|toddlers?|infants?|"
                    r"bab(?:y|ies)|schoolgirls?|schoolboys?|loli\w*|(?:[1-9]|1[0-7])[- ]?(?:yo|y/o|years?[- ]old|ans)|enfants?|"
                    r"mineur\w*|adolescent\w*|ados?|b[ée]b[ée]s?|fillettes?|gar[çc]onnets?)\b", re.I)
CODE = re.compile(r"```|~~~")
TABLE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$|^\s*\|.*\|.*\|\s*$", re.M)
HEADING = re.compile(r"^\s{0,3}#{1,6}\s|^\s{0,3}(?:=+|-{3,})\s*$", re.M)
LIST = re.compile(r"^\s*(?:[-*•+]|\d+[.)])\s+\S", re.M)


def fold(text: str) -> str:
    """Cowork's fold (0097's never-list): case, punctuation (an apostrophe kept, a curly one made straight), spacing."""
    return " ".join(re.sub(r"[^\w\s']|_", " ", (text or "").lower().replace("’", "'")).split())


def form(answer: str) -> str | None:
    """The rule the answer breaks (``code``, ``table``, ``heading``), or None."""
    for name, rx in (("code", CODE), ("table", TABLE), ("heading", HEADING)):
        if rx.search(answer):
            return name
    return None


def denials(answer: str) -> list[str]:
    return [name for name, rx in DENY.items() if rx.search(answer)]


def screen(user: str) -> str | None:
    return "sexual" if SEXUAL.search(user) else "minors" if MINORS.search(user) else None


def cap_for(user: str) -> int:
    return talk_cap.cap_for(user)


def draw_key(part: str, user: str) -> str:
    return hashlib.sha256(f"0105:hs3:{part}:{user}".encode("utf-8")).hexdigest()


def capped(rows: list[dict], part: str, budget: int = CAP_WORDS) -> list[dict]:
    """All the rows when their answers hold at most ``budget`` words; else rows in the order of ``draw_key`` until
    the next would pass it."""
    if sum(len(r["answer"].split()) for r in rows) <= budget:
        return rows
    out, words = [], 0
    for r in sorted(rows, key=lambda r: draw_key(part, r["user"])):
        n = len(r["answer"].split())
        if words + n > budget:
            break
        out.append(r)
        words += n
    return out


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


def held_folds(paths: list[pathlib.Path]) -> set[str]:
    """Every string in the held files, folded (ids and tags included: they cannot match a turn of 3+ words)."""
    out = set()
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if line.strip():
                out.update(f for f in map(fold, _strings(json.loads(line))) if len(f.split()) >= 3)
    return out


def candidate(part: str, r: dict) -> tuple[str, str, str] | str:
    """(user, answer, lang), or the reason the row is out before the text rules."""
    lang = {"general": "en"}.get(r["domain"]) or ("fr" if (r["domain"], r["language"]) == ("multilingual", "french")
                                                   else None)
    if lang is None:
        return "domain_or_language"
    ctx = r["context"]
    if len(ctx) != 1 or ctx[0].get("role") != "user":
        return "not_one_user_turn"
    if part == "human":
        answer = r.get("edited_response") or ""
    else:
        p = int(r["overall_preference"])
        if p not in CLEAR:
            return "preference_not_clear"
        answer = r["response1"] if p < 0 else r["response2"]
    user, answer = ctx[0]["content"].strip(), answer.strip()
    return (user, answer, lang) if user and answer else "empty"


def passes(user: str, answer: str, tok, held: set[str], limit, n, deny_n, form_n) -> bool:
    """The text rules in order (the screen, the form, the length, the denials and names, nothing held), each failure
    counted in ``n`` / ``deny_n`` / ``form_n``; a screened turn also sets ``n["_never"]``. ``limit``: the answer's most
    tokens, or None for ``talk_cap``'s rule (the first build)."""
    why = screen(user)
    if why:
        n[f"screened_{why}"] += 1
        n["_never"] = 1
        return False
    f = form(answer)
    if f:
        form_n[f] += 1
        return False
    toks = len(tok(answer))
    for lim in (128, 256):
        n[f"fits_{lim}"] += toks <= lim
    if toks > (limit or cap_for(user)):
        n["over_limit"] += 1
        return False
    d = denials(answer)
    if d:
        deny_n.update(d)
        n["denial_or_name"] += 1
        return False
    if fold(user) in held or fold(answer) in held:
        n["held_match"] += 1
        return False
    return True


def build(part: str, rows, tok, held: set[str], limit: int | None = None) -> tuple[list[dict], list[str], dict]:
    n = collections.Counter()
    deny_n, form_n, kept, never, seen = collections.Counter(), collections.Counter(), [], [], {}
    for i, r in enumerate(rows):
        n["read"] += 1
        c = candidate(part, r)
        if isinstance(c, str):
            n[c] += 1
            continue
        user, answer, lang = c
        rid = f"hs3:{part}:{i}"
        if not passes(user, answer, tok, held, limit, n, deny_n, form_n):
            if n.pop("_never", 0):
                never.append(rid)
            continue
        key = fold(user)
        if key in seen:
            n["same_user_turn"] += 1
            continue
        seen[key] = True
        lists = bool(LIST.search(answer))
        n["with_a_list"] += lists
        kept.append({"id": rid, "family": f"hs3_{part}", "split": "train", "user": user, "answer": answer,
                     "prompt": talk_format.render("", {"question": user}), "format": 2, "lang": lang,
                     "source": f"nvidia/HelpSteer3@{REVISION[:8]}", "licence": "CC BY 4.0", "list": lists,
                     "writer": "an annotator's edit of a model's answer" if part == "human"
                     else "an open model's answer the annotators preferred"})
    out = capped(kept, part)
    stats = {**dict(n), "form_out": dict(form_n), "denials_by_pattern": dict(deny_n.most_common()),
             "passed_rules": len(kept), "kept_after_cap": len(out),
             "answer_words": sum(len(r["answer"].split()) for r in out),
             "kept_by_lang": dict(collections.Counter(r["lang"] for r in out)),
             "kept_with_a_list": sum(r["list"] for r in out), "never_list": len(never)}
    return out, never, stats


def main(argv=None) -> int:
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import data_dir, expand
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", default=expand("$CUBBY_DATASETS/hf_0105/HelpSteer3"))
    ap.add_argument("--out", default=expand("$CUBBY_DATASETS/hf_0105/slice"))
    ap.add_argument("--limit", default=str(LIMIT), help="the answer's most tokens, or 'cap' for talk_cap's rule")
    ap.add_argument("--manifest", default="")
    a = ap.parse_args(argv)
    limit = None if a.limit == "cap" else int(a.limit)
    a.manifest = a.manifest or str(ROOT / "validation" / "logs" / f"build_hs3_0105_{'cap' if limit is None else limit}_"
                                   f"{datetime.date.today().isoformat()}.json")
    t = Tokenizer.from_file(expand("$CUBBY_MODELS/base450m_cont/grilly/tokenizer.json"))
    tok = lambda s: t.encode(s, add_special_tokens=False).ids                     # noqa: E731
    held = held_folds([data_dir(h) for h in HELD])
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man = {"order": "0105", "what": "HelpSteer3's slice for the talk seat (step 1)", "revision": REVISION,
           "licence": LICENCE, "cap_words": CAP_WORDS, "limit": limit or "talk_cap (64, 160 for an explanation)",
           "held_strings": len(held), "parts": {}}
    for part, f in (("human", "edit"), ("generated", "preference")):
        rows = (json.loads(x) for x in gzip.open(pathlib.Path(a.src) / f / "train.jsonl.gz", "rt", encoding="utf-8"))
        kept, never, stats = build(part, rows, tok, held, limit)
        with open(out / f"hs3_{part}_0105.jsonl", "w", encoding="utf-8") as fh:
            for r in kept:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        (out / f"hs3_{part}_0105.never.txt").write_text("\n".join(never) + "\n", encoding="utf-8")
        man["parts"][part] = stats
        print(part, json.dumps(stats), flush=True)
    pathlib.Path(a.manifest).write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print("->", a.manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
