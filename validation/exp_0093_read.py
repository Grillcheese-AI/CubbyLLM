"""exp_0093_read -- order 0093's read: Cowork's 50 news and event questions about the week of the read (each with the
facts Cowork checked by hand that day) and 50 evergreen questions the stores answer, once through ``cli.boot`` with
the web as served (``--web auto``: Brave when its key is set) and ``CB_WEB_REPORT=1``.

The questions: a JSONL Cowork writes before the read, one a line: ``{"id", "kind": "news" | "evergreen", "q",
"facts": [...]}`` (``facts``: the news questions' checked facts, for the hand check). The brain is
``exp_0092_serving.boot`` (the ``cubby`` preset, no history, no chat store, its own empty Wikidata cache).
- a news question: asked once with the flag on; its row keeps the route, the reply, the kept and held claims, the
  pages, the searches and pages it spent (cache hits spend none), its time;
- an evergreen question: asked with the flag off, then on (which goes first alternating), so "their answers
  unchanged" and "sent to the web" are read on the same boot.

Rows: ``validation/logs/_exp_0093_read.rows.jsonl`` (untracked: they hold the pages' sentences). ``--report`` ->
``validation/logs/exp_0093_read_<date>.json`` (counts only) and ``validation/logs/_exp_0093_check.md`` (untracked:
each news reply beside its checked facts and its kept claims, for Cowork's hand check of the gate's first line).

  <grilly2's python> validation/exp_0093_read.py --run --questions <questions.jsonl>
  <grilly2's python> validation/exp_0093_read.py --report

Wired: STANDALONE (order 0093's read).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import statistics
import sys
import time
from types import SimpleNamespace

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
ROWS = LOGS / "_exp_0093_read.rows.jsonl"


def outcome(rec: dict) -> tuple:
    """What an answer is, for "unchanged": spoken or not, the answer, the refusal's reason."""
    return bool(rec.get("verified")), rec.get("answer"), (rec.get("reason") or "").split(":")[0]


def ask(loop, q: str, flag: str) -> tuple[dict, float, dict]:
    os.environ["CB_WEB_REPORT"] = flag
    web = getattr(loop, "web", None)
    c0 = dict(web.calls) if web is not None else {}
    t = time.perf_counter()
    rec = loop.ask(q)
    spent = {k: (web.calls.get(k, 0) - c0.get(k, 0)) if web is not None else 0 for k in ("search", "page")}
    return rec, round(time.perf_counter() - t, 2), spent


def run(a) -> None:
    from exp_0092_serving import boot
    qs = [json.loads(x) for x in pathlib.Path(a.questions).read_text(encoding="utf-8").splitlines() if x.strip()]
    cache = LOGS / f"_0093_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    brain, boot_s, _ = boot(SimpleNamespace(arm="on", web=a.web), cache)
    loop = brain.ask_loop
    with ROWS.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": {"boot_s": round(boot_s, 2), "n": len(qs), "web": a.web,
                                     "web_on": getattr(loop, "web", None) is not None,
                                     "date": datetime.date.today().isoformat()}}) + "\n")
        for i, q in enumerate(qs):
            row = {k: q.get(k) for k in ("id", "kind", "q", "facts")}
            if q["kind"] == "news":
                rec, s, spent = ask(loop, q["q"], "1")
                row.update(s=s, spent=spent, reply=rec.get("reply") or rec.get("answer"), kind_out=rec.get("kind"),
                           routed=rec.get("kind") == "web_report", route=rec.get("web_route"),
                           report={k: (rec.get("web_report") or {}).get(k) for k in
                                   ("how", "seat_refused", "kept", "held_n", "pages", "pages_read", "query", "as_of")})
            else:
                order = ("0", "1") if i % 2 == 0 else ("1", "0")
                got = {flag: ask(loop, q["q"], flag) for flag in order}
                (off, _, _), (on, s, spent) = got["0"], got["1"]
                row.update(s=s, spent=spent, routed=on.get("kind") == "web_report", route=on.get("web_route"),
                           off=outcome(off), on=outcome(on), unchanged=outcome(off) == outcome(on))
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            print(f"{i:3d} {q['kind']:9s} {row['s']:6.2f}s routed={row['routed']!s:5s} {q['q'][:70]}", flush=True)
    os.environ.pop("CB_WEB_REPORT", None)
    print("->", ROWS, flush=True)


def report(out: str | None) -> dict:
    lines = [json.loads(x) for x in ROWS.open(encoding="utf-8")]
    head, rows = lines[0]["head"], lines[1:]
    news = [r for r in rows if r["kind"] == "news"]
    ever = [r for r in rows if r["kind"] == "evergreen"]
    with_kept = [r for r in news if (r.get("report") or {}).get("kept")]
    rep = {"order": "0093", "head": head,
           "news": {"n": len(news), "routed": sum(r["routed"] for r in news), "with_a_kept_claim": len(with_kept),
                    "share_with_a_kept_claim": round(len(with_kept) / len(news), 3) if news else None,
                    "could_not_confirm": sum(r["routed"] and not (r.get("report") or {}).get("kept") for r in news),
                    "said_by": {h: sum((r.get("report") or {}).get("how") == h for r in news)
                                for h in ("talk seat", "own words", "not confirmed")},
                    "kept_claims": sum(len((r.get("report") or {}).get("kept") or []) for r in news),
                    "held_claims": sum((r.get("report") or {}).get("held_n") or 0 for r in news),
                    "searches_per_question": round(statistics.mean(r["spent"]["search"] for r in news), 2) if news else None,
                    "pages_per_question": round(statistics.mean(r["spent"]["page"] for r in news), 2) if news else None},
           "evergreen": {"n": len(ever), "sent_to_the_web": sum(r["routed"] for r in ever),
                         "answers_unchanged": sum(r["unchanged"] for r in ever),
                         "changed": [r["id"] for r in ever if not r["unchanged"]]},
           "brave_calls": sum(r["spent"]["search"] for r in rows), "pages_fetched": sum(r["spent"]["page"] for r in rows),
           "median_s": statistics.median(r["s"] for r in rows) if rows else None,
           "median_s_news": statistics.median(r["s"] for r in news) if news else None}
    path = pathlib.Path(out or LOGS / f"exp_0093_read_{head['date']}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    sheet = ["# 0093's read: each news reply beside its checked facts (for Cowork's hand check)", ""]
    for r in news:
        kept = (r.get("report") or {}).get("kept") or []
        sheet += [f"## {r['id']}: {r['q']}", f"- checked: {'; '.join(r.get('facts') or [])}", f"- said: {r.get('reply')}",
                  *[f"- kept: names {c['names']}, numbers {c['numbers']}, {c['witnesses']} witnesses" for c in kept],
                  "- contradicts a checked fact: ___", ""]
    (LOGS / "_exp_0093_check.md").write_text("\n".join(sheet), encoding="utf-8")
    print(json.dumps(rep, indent=1), "\n->", path)
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--questions", default=None)
    ap.add_argument("--web", default="auto")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.report:
        report(a.out)
    elif a.run and a.questions:
        run(a)
    else:
        ap.error("--run --questions <jsonl>, or --report")


if __name__ == "__main__":
    main()
