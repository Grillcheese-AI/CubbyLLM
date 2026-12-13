"""Order 0131, step 1's redo: ElevenLabs' character timestamps for the pangram's readings, saved beside each file.

    python validation/fetch_0131_alignments.py --store <the ear store's pangram_0131 folder>          # ElevenLabs' readings
    python validation/fetch_0131_alignments.py --store <...> --nick                                  # Nick's readings

- **ElevenLabs' readings** (development material): each reading's own alignment, from its history item (``GET
  /v1/history`` filtered by voice, then ``GET /v1/history/{id}``'s ``alignments``). The two takes of a voice share a
  text, so a history item is matched to a reading by its words' start times against the manifest's (ElevenLabs' own,
  on a 40 ms grid). A reading whose item carries no alignment is reported, not guessed.
- **Nick's readings** (``nick_take*.wav``, the held set; Nick 2026-12-12, "ElevenLabs aligns mine"): ElevenLabs'
  forced alignment (``POST /v1/forced-alignment``) with the pangram's text. Fetched and frozen before anything reads
  Nick's audio through the cochlea; the only check is that the alignment covers the sentence's 23 words. An existing
  ``.chars.json`` is never overwritten.

The key is read from ``validation/.env``, or the file ``CUBBY_DOTENV`` names (a checkout without its own) (Nick, 2026-12-12: "Code B may use the key") and never printed, logged or
put in an error: an HTTP failure reports its status only. Output: ``<file>.chars.json`` = {"source", "characters",
"start", "end", ...}. Nothing of the audio is copied.

Wired: STANDALONE (order 0131's labels; it fetches, so it lives in validation/, never in cubbyllm/).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

__wiring__ = "STANDALONE"
API = "https://api.elevenlabs.io/v1"
ENV = pathlib.Path(os.environ.get("CUBBY_DOTENV") or pathlib.Path(__file__).resolve().parent / ".env")


def _key() -> str:
    for line in ENV.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if m and re.search(r"ELEVEN|XI_API", m.group(1), re.I):
            v = m.group(2).strip().strip('"').strip("'")
            if v:
                return v
    raise SystemExit("no ElevenLabs key found in validation/.env")


def _call(key: str, path: str, data: bytes | None = None, ctype: str | None = None) -> dict:
    req = urllib.request.Request(API + path, data=data, method="POST" if data is not None else "GET")
    req.add_header("xi-api-key", key)
    if ctype:
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:                     # the status and the API's own detail: nothing of the request
        try:
            detail = json.loads(e.read().decode("utf-8", "replace")).get("detail")
        except (ValueError, AttributeError):
            detail = None
        raise SystemExit(f"ElevenLabs answered {e.code} on {path.split('?')[0]}: {str(detail)[:300]}") from None


def words_of(chars: list[str], start: list[float]) -> list[float]:
    """The start time of each word (a run of non-space characters)."""
    out, prev = [], " "
    for c, s in zip(chars, start):
        if not c.isspace() and prev.isspace():
            out.append(float(s))
        prev = c
    return out


def said(it: dict) -> str:
    """An item's text: its own, else its alignment's characters (a Flow's items list with no text)."""
    al = (it.get("alignments") or {}).get("alignment") or {}
    return " ".join((it.get("text") or "".join(al.get("characters") or [])).split())


def match(items: list[dict], reading: dict, used: set) -> tuple[dict | None, float]:
    """The unused item saying the reading's text whose words start closest to the reading's (median absolute
    difference, seconds)."""
    want = [w["start"] for w in reading["words"]]
    text = " ".join(reading["text"].split())
    best, gap = None, float("inf")
    for it in items:
        if it["history_item_id"] in used or said(it) != text:
            continue
        al = (it.get("alignments") or {}).get("alignment") or {}
        got = words_of(al.get("characters") or [], al.get("character_start_times_seconds") or [])
        if len(got) != len(want):
            continue
        g = sorted(abs(a - b) for a, b in zip(got, want))[len(want) // 2]
        if g < gap:
            best, gap = it, g
    return best, gap


def absolute_ends(start: list[float], end: list[float]) -> tuple[list[float], str]:
    """The characters' ends as times. A Flow's history items give each character's duration in
    ``character_end_times_seconds`` (start + it is the next start); those are made absolute. Anything else with an end
    before its start is refused."""
    if all(b >= a for a, b in zip(start, end)):
        return list(end), "end times"
    if all(abs(a + d - n) < 1e-3 for a, d, n in zip(start, end, start[1:])):
        return [round(a + d, 6) for a, d in zip(start, end)], "durations, made absolute here"
    raise SystemExit("the alignment's ends are neither end times nor durations")


def elevenlabs(store: pathlib.Path, key: str) -> list[dict]:
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    report, cache, used = [], {}, set()
    for r in man["readings"]:
        vid = r["voice_id"]
        if vid not in cache:                             # a Flow's items list with no text: each item's own detail decides
            q = urllib.parse.urlencode({"voice_id": vid, "page_size": 100})
            cache[vid] = [_call(key, f"/history/{h['history_item_id']}") for h in _call(key, f"/history?{q}").get("history", [])]
        it, gap = match(cache[vid], r, used)
        out = store / (r["file"] + ".chars.json")
        if it is None:
            report.append({"file": r["file"], "found": False, "items_for_the_voice": len(cache[vid]),
                           "saying_its_text": sum(said(i) == " ".join(r["text"].split()) for i in cache[vid])})
            continue
        used.add(it["history_item_id"])
        al = it["alignments"]["alignment"]
        end, given = absolute_ends(al["character_start_times_seconds"], al["character_end_times_seconds"])
        out.write_text(json.dumps({"source": "elevenlabs history alignment", "history_item_id": it["history_item_id"],
                                   "text": said(it), "characters": al["characters"],
                                   "start": al["character_start_times_seconds"], "end": end, "ends_given_as": given,
                                   "word_start_gap_s": round(gap, 4)}, indent=0), encoding="utf-8")
        report.append({"file": r["file"], "found": True, "word_start_gap_s": round(gap, 4), "chars": len(al["characters"])})
    return report


def nick(store: pathlib.Path, key: str, text: str) -> list[dict]:
    report = []
    for f in sorted(store.glob("nick_take*.wav")):
        out = store / (f.name + ".chars.json")
        if out.exists():                                     # frozen: never refetched
            report.append({"file": f.name, "frozen": True})
            continue
        b = uuid.uuid4().hex
        body = (f"--{b}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n{text}\r\n"
                f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{f.name}\"\r\n"
                f"Content-Type: audio/wav\r\n\r\n").encode("utf-8") + f.read_bytes() + f"\r\n--{b}--\r\n".encode("utf-8")
        got = _call(key, "/forced-alignment", body, f"multipart/form-data; boundary={b}")
        chars = got.get("characters", [])
        absolute_ends([c["start"] for c in chars], [c["end"] for c in chars])     # refuses a malformed one before it freezes
        words = [w for w in got.get("words", []) if w.get("text", "").strip()]
        out.write_text(json.dumps({"source": "elevenlabs forced alignment (Nick, 2026-12-12)", "text": text,
                                   "characters": [c["text"] for c in chars], "start": [c["start"] for c in chars],
                                   "end": [c["end"] for c in chars], "loss": got.get("loss"),
                                   "words": len(words)}, indent=0), encoding="utf-8")
        report.append({"file": f.name, "words": len(words), "covers_the_sentence": len(words) == 23})
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--nick", action="store_true")
    a = ap.parse_args()
    store = pathlib.Path(a.store)
    key = _key()
    if a.nick:
        man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
        text = next(r["text"] for r in man["readings"] if r.get("variant") == "original")
        rep = nick(store, key, text)
    else:
        rep = elevenlabs(store, key)
    for r in rep:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
