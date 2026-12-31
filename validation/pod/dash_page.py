"""dash_page -- order 0182's dashboard page: one self-contained HTML page from a run's state (``dash_state``).

Every field of item 5: the job and its block, the step, train and validation loss (with the chart, ``dash_chart``),
tokens a second, the card's use and memory, the box's age, the job's spend against its ceiling and the program's
against the sum of the ledger's envelopes, the time left, the probe interval, and the generations grouped by item
5's styles, newest step first with the earlier steps kept. Served live, the page swaps its parts in from
/parts.json (no reload; Nick, 2026-12-30). On a made state (``sample``) the page says "sample" in its title, in a banner
and in every section. Everything from the state is escaped here, in the page and in its parts. Nothing outside
is loaded: the styles, the script and the logo are inlined, and the live page fetches only its own server's
/parts.json, so it reads the same on the box, through the tunnel, and at home.

Wired: STANDALONE (dash_view.py serves it).
"""
from __future__ import annotations

import base64
import html
import os

import dash_chart
import dash_detail  # noqa: E402
import dash_state as S

__wiring__ = "STANDALONE"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOKENS = os.path.join(ROOT, "dashboard", "brand", "cubby-tokens.css")
LOGO = os.path.join(ROOT, "dashboard", "brand", "cubby-logo-white.svg")    # Nick's logos, the 2026-12 rework
ICON = os.path.join(ROOT, "dashboard", "brand", "cubby-app-icon.svg")
e = html.escape


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _utc(iso: str) -> str:
    t = S.when(iso)
    return t.astimezone(S.datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if t else iso


def _hours(h) -> str:
    if h is None:
        return "—"
    return f"{h * 60:.0f} min" if h < 1 else f"{h:,.1f} h"


def _tile(label: str, value: str, note: str = "", meter: float | None = None) -> str:
    bar = ""
    if meter is not None:
        cls = "bad" if meter >= .95 else "warn" if meter >= .8 else ""
        bar = f'<div class="meter {cls}"><span style="width:{min(meter, 1) * 100:.1f}%"></span></div>'
    return (f'<div class="tile"><div class="label">{e(label)}</div><div class="value">{e(value)}</div>{bar}'
            f'<div class="note">{e(note)}</div></div>')


def tiles(st: dict, d: dict) -> str:
    sp, card, pr = st["spend"], st["card"], st["probe"]
    share = st["step"] / st["steps_total"] if st["steps_total"] else 0
    left = (f"to done ({_hours(d['to_ceiling_h'])} to the ceiling)" if d["binds"] == "done"
            else f"to the ceiling ({_hours(d['to_done_h'])} to done)")
    job_note = f"of the job's ${sp['ceiling_usd']:,.2f} ceiling, {d['job_share'] * 100:.0f}%" if d["job_share"] is not None else ""
    probe_note = (f"widened to keep 3%: {pr['share_pct']:.1f}% of the wall time" if pr["widened"]
                  else f"{pr['share_pct']:.1f}% of the wall time (the line is 3%)")
    if pr.get("full_every"):
        k = pr["full_every"]
        probe_note += "; the full set at every checkpoint" if k == 1 else f"; the full set every {k} checkpoints"
    return '<div class="tiles">' + "".join([
        _tile("Step", f"{st['step']:,}", f"of {st['steps_total']:,} ({share * 100:.1f}%)" if st["steps_total"]
              else "the total is not known: a bench, or a run not sized yet"),     # never "of 0 (0.0%)"
        _tile("Train loss", "—" if d["train"] is None else f"{d['train']:.3f}", f"at step {st['step']:,}"),
        _tile("Validation loss", "—" if d["val"] is None else f"{d['val']:.3f}",
              "" if d["val_step"] is None else f"at step {d['val_step']:,}"),
        _tile("Tokens a second", f"{st['tokens_per_s']:,.0f}", f"{st['steps_per_s']:.2f} steps a second"),
        _tile("Card use", f"{card['use_pct']:.0f}%"),
        _tile("Card memory", f"{card['mem_used_gb']:.1f} of {card['mem_total_gb']:.0f} GB",
              meter=card["mem_used_gb"] / card["mem_total_gb"] if card["mem_total_gb"] else None),
        _tile("Box age", _hours(d["box_age_h"]), f"{st['box']['type']}, since {_utc(st['box']['started'])}"),
        _tile("Job spend", f"${sp['job_usd']:,.2f}", job_note, meter=d["job_share"]),
        _tile("Program spend", f"${sp['program_usd']:,.2f}",
              f"of ${d['program_usd']:,.0f} in {len(sp['envelopes'])} envelopes, {d['program_share'] * 100:.1f}%",
              meter=d["program_share"]),
        _tile("Time left", _hours(d["time_left_h"]), left),
        _tile("Probes", f"every {pr['every']:,} steps", probe_note),
    ]) + "</div>"


def generations(st: dict) -> str:
    out, labels = [], dict(S.STYLES)
    for style, probes in S.by_style(st).items():
        cls = "style code" if style == "programs" else "style"
        out.append(f'<div class="{cls}" id="g-{style}"><h3>{e(labels[style])} <span class="sub">'
                   f'{len(probes)} probe{"s" if len(probes) != 1 else ""}</span></h3>')
        if not probes:
            out.append('<p class="empty">No probe of this style yet.</p>')
        for p in probes:
            meta = " · ".join(x for x in (p["id"], p["lang"], p.get("expect_lang") and f"a reply in {p['expect_lang']}",
                                          p.get("source_id") and f"item {p['source_id']}") if x)
            out.append(f'<div class="probe"><div class="meta">{e(meta)}</div>')
            if p.get("turns"):
                out.append('<div class="turns">' + "".join(
                    f'<div><b>{e(t.get("who", ""))}:</b> {e(t.get("text", ""))}</div>' for t in p["turns"]) + "</div>")
            out.append(f'<div class="ask">{e(p["prompt"])}</div>')
            if p.get("ref"):                         # for the reader's eye: nothing compares the output with it
                out.append(f'<div class="ref"><span class="step">for the eye</span>{e(p["ref"])}</div>')
            (step, text), rest = p["runs"][0], p["runs"][1:]
            out.append(f'<div class="out"><span class="step">step {step:,}</span>{e(text)}</div>')
            if rest:
                out.append(f'<details class="earlier" data-key="earlier-{e(p["id"])}"><summary>earlier steps ({len(rest)})</summary>' + "".join(
                    f'<div><span class="step">step {s:,}</span>{e(t)}</div>' for s, t in rest) + "</details>")
            out.append("</div>")
        out.append("</div>")
    return "".join(out)


def _icon() -> str:
    icon = _read(ICON)
    src = f"data:image/svg+xml;base64,{base64.b64encode(icon.encode()).decode()}" if icon else "data:,"
    return f"<link rel='icon' href='{src}'>"


def parts(st: dict) -> dict:
    """The page's live parts, rendered and escaped here: what /parts.json gives the page to swap in, no reload."""
    bad = S.check(st)
    if bad:
        return {"error": "The state can't be shown: " + "; ".join(bad)}
    job, d = st["job"], S.derived(st)
    return {"written": st["written"],
            "title": f"{'SAMPLE · ' if st.get('sample') else ''}Cubby run · {job['id']} · step {st['step']:,}",
            "sub": f"order {e(job['order'])} · block {e(job['block'])} · until {e(job['until'])} · state written "
                   f"{e(_utc(st['written']))} · read-only",
            "now": tiles(st, d) + dash_detail.detail(st), "loss": dash_chart.chart(st["loss"]), "gens": generations(st)}


def render(st: dict, live: bool = False) -> str:
    """The page. ``live`` (served by dash_view): it fetches /parts.json and swaps the parts in place, no reload."""
    pt = parts(st)
    if "error" in pt:
        return ("<!DOCTYPE html><meta charset='utf-8'><title>Cubby run: the state is incomplete</title><pre>"
                + e(pt["error"]) + "</pre>")
    sample = bool(st.get("sample"))
    tag = '<span class="tag">sample</span>' if sample else ""
    logo = _read(LOGO)
    img = (f'<img alt="Cubby" src="data:image/svg+xml;base64,{base64.b64encode(logo.encode()).decode()}">'
           if logo else "<b>Cubby</b>")
    nav = " ".join(f'<a href="#g-{s}">{e(n)}</a>' for s, n in S.STYLES)
    return "".join([
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>", _icon(),
        f"<title>{e(pt['title'])}</title>",
        f"<style>{_read(TOKENS)}\n{_read(os.path.join(HERE, 'dash', 'dash.css'))}</style></head>",
        f"<body data-live='{1 if live else 0}' data-written='{e(pt['written'])}'>",
        '<div class="banner">SAMPLE: made numbers and made lines, not a run. No box is up.</div>' if sample else "",
        '<div class="wrap"><header>', img,
        f"<div><h1>Training run · {e(st['job']['id'])}{tag}</h1><div class='sub' id='p-sub'>{pt['sub']}</div>"
        "<div class='sub' id='p-live'></div></div></header>",
        f'<nav><a href="#now">Now</a><a href="#loss">Loss</a><a href="#gens">Generations</a> {nav}</nav>',
        f'<section id="now"><h2>Now{tag}</h2><div id="p-now">{pt["now"]}</div></section>',
        f'<section id="loss"><h2>Loss by step{tag}</h2><div id="p-loss">{pt["loss"]}</div></section>',
        f'<section id="gens"><h2>Generations, by style, newest step first{tag}</h2>'
        f'<p class="sub">For watching and reading: no line here is scored.</p><div id="p-gens">{pt["gens"]}</div></section>',
        f"<footer>{'A made state (dash_sample.py). ' if sample else ''}Order 0182's page, read-only; "
        "on the box it listens on 127.0.0.1 only.</footer></div>",
        f"<script>{_read(os.path.join(HERE, 'dash', 'dash.js'))}</script></body></html>"])
