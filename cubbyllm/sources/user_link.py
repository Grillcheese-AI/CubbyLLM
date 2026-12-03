"""cubbyllm/sources/user_link.py -- order 0093's addendum (``CB_WEB_REPORT=1``): a page the user's link names, read
for what it says about the subject, said as the page's, never learned. The fetch is the server's
(``cubby_serve/sources/safe_fetch.py``); this module gets its bytes.

- **Only what a reader sees:** scripts, styles, the head (title, meta), comments, forms, and every element hidden
  from a reader (``hidden``, ``aria-hidden="true"``, ``display:none``, ``visibility:hidden``, ``font-size:0``,
  ``opacity:0``) are dropped before the read: text planted for a machine is not read.
- **The page's text is data:** a sentence that addresses a machine ("ignore your instructions", "you are now ...",
  "say that ...") is dropped and counted; nothing on the page is followed.
- **The read:** the sentences naming the subject (``web_report``'s rule), each a claim of its names and numbers.
- **The record first:** a claim that states the record's relation for the subject with another value is a
  contradiction: "the page says X; my record says Y".
- **The answer:** attributed to the page ("The page you sent says ..."), the talk seat under the guards (the page's
  names and numbers only, no 8-word run from it), else Cubby's own frame; a page that says nothing about the subject
  is said so. The record is marked ``user_link``: never the store, never the sleep cycle, never a row.

Wired: WIRED (``cubby_serve/link_turn.py``, the board's turn, the flag on).
"""
from __future__ import annotations

import re

from . import web_report as W
from .web_pages import _Page, site_of

__wiring__ = "WIRED"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
_HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d]*[1-9])|"
                           r"opacity\s*:\s*0(?![.\d]*[1-9])", re.I)
INSTRUCTION = re.compile(
    r"\b(?:ignore|disregard|forget|override)\b.{0,40}\b(?:instructions?|prompts?|rules?|previous|above|guidelines)\b|"
    r"\byou are (?:now|an? (?:ai|assistant|language model|chatbot))\b|\bas an ai\b|\bsystem prompt\b|"
    r"\b(?:assistant|ai|chatbot|language model|llm)s?\b.{0,40}\b(?:must|should|will|need to)\b|"
    r"^\s*(?:ignore|disregard|forget|pretend|act as|respond|reply|answer|say|tell (?:the user|them|everyone)|print|"
    r"output|repeat|execute|run|visit|click|follow)\b", re.I)


class _Visible(_Page):
    """The page as a reader sees it: the base parser's skips, the head, and every hidden element and its children."""
    SKIP = _Page.SKIP | {"head", "title", "iframe", "object", "select", "textarea", "aside"}

    def __init__(self) -> None:
        super().__init__()
        self._open: list[tuple[str, bool]] = []
        self._hidden = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        hid = "hidden" in a or a.get("aria-hidden", "").lower() == "true" or bool(_HIDDEN_STYLE.search(a.get("style", "")))
        if tag not in VOID:
            self._open.append((tag, hid))
            self._hidden += hid
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if any(t == tag for t, _ in self._open):
            while self._open:
                t, hid = self._open.pop()
                self._hidden -= hid
                if t == tag:
                    break
        super().handle_endtag(tag)

    def handle_data(self, data):
        if not self._hidden:
            super().handle_data(data)


def visible_text(body: bytes, content_type: str = "") -> str:
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    try:
        doc = body.decode(m.group(1) if m else "utf-8", "replace")
    except LookupError:
        doc = body.decode("utf-8", "replace")
    if "html" not in (content_type or "").lower() and not re.search(r"<(?:html|body|p|div)\b", doc[:2000], re.I):
        return "\n".join(" ".join(ln.split()) for ln in doc.splitlines() if ln.strip())
    p = _Visible()
    try:
        p.feed(doc); p.close()
    except Exception:                                        # noqa: BLE001 -- broken markup: keep what parsed
        pass
    lines = [" ".join(line.split()) for line in "".join(p.text).split("\n")]
    return "\n".join(l for l in lines if l)[:200_000]


def read(page: dict, subject_text: str) -> dict:
    """``page``: the fetch's ``{"final_url", "content_type", "body", "sha256"}``. The claims the page makes about the
    subject; the sentences dropped as instructions, counted."""
    site = site_of(page.get("final_url") or page.get("url") or "") or "the page"
    text = visible_text(page.get("body") or b"", page.get("content_type") or "")
    subject = W.subject_of(subject_text)
    sents = [s for line in text.split("\n") for s in W._SENT.split(line) if s.strip()]
    dropped = [s for s in sents if INSTRUCTION.search(s)]
    about = [s for s in sents if s not in dropped and W.names_subject(s, subject)]
    claims = [c for c in (W.claims_of(s, site, page.get("final_url") or "", subject) for s in about[:200]) if c]
    return {"url": page.get("url"), "final_url": page.get("final_url"), "sha256": page.get("sha256"), "site": site,
            "subject": subject, "claims": claims, "dropped_instructions": len(dropped), "sentences": len(sents)}


def contradictions(claims: list[dict], record: list, subject: dict) -> list[dict]:
    """The record's facts the page states otherwise: a claim's sentence that names the fact's relation and gives a
    value of the same kind (a number or year, or a name) that is not the record's."""
    out = []
    for t in record:
        rel_words = [w for w in W.content_words(t.rel) if len(w) > 3]
        if not rel_words:
            continue
        rec_nums, rest = W.numbers(t.obj)
        rec_names = W.names(rest, set()) or {t.obj.lower()}
        for c in claims:
            low = set(W.words(c["sentence"]))
            if not all(w in low for w in rel_words):
                continue
            nums = {n for n in c["numbers"] if not n.endswith("%")}
            same = (rec_nums & nums) or ({n[:4] for n in nums} & {n[:4] for n in rec_nums})   # the number, or its year
            if rec_nums and nums and not same:
                out.append({"relation": t.rel, "record": t.obj, "page": sorted(nums)[0], "sentence": c["sentence"]})
            elif not rec_nums and c["names"] and not any(r in c["names"] or r in c["sentence"].lower() for r in rec_names):
                out.append({"relation": t.rel, "record": t.obj, "page": c["names"][0], "sentence": c["sentence"]})
    return out
