"""dash_chart -- order 0182's loss chart: train and validation loss by step, one axis, drawn as SVG on the server.

The marks follow the dataviz method: 2px lines, end dots r=4 with a 2px surface ring, hairline solid grid, a legend
for the two series and direct end labels when the ends sit apart, and a table view under it. The colors are the
reference palette's dark slots 1 and 2 (#338ced, #e76624), checked on the page's panel #0F1A2A (all six checks
pass). The crosshair and tooltip are ``dash/dash.js``, reading the data from the page's JSON block.

Wired: STANDALONE (dash_page.py).
"""
from __future__ import annotations

import html
import json
import math

__wiring__ = "STANDALONE"

W, H = 1040, 320                         # about the panel's width, so the ticks keep their size
L, R, T, B = 52, 84, 16, 34              # the plot's margins: the right one holds the end labels
SERIES = (("train", "Train loss", "var(--s1)"), ("val", "Validation loss", "var(--s2)"))


def ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    """Clean round ticks covering lo..hi."""
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    first = math.floor(lo / step) * step
    return [round(first + i * step, 10) for i in range(int(math.ceil((hi - first) / step)) + 1)]


def _num(v: float) -> str:
    return f"{v:,.0f}" if abs(v) >= 1000 else (f"{v:g}" if v == int(v) else f"{v:.2f}".rstrip("0").rstrip("."))


def chart(points: list[dict]) -> str:
    """The legend, the SVG, the data for the hover layer, and the table view, as one HTML fragment."""
    if not points:
        return '<p class="empty">No loss logged yet.</p>'
    xs = [p["step"] for p in points]
    ys = [p[k] for p in points for k, _, _ in SERIES if p.get(k) is not None]
    yt, xt = ticks(min(ys), max(ys)), ticks(min(xs), max(xs), 6)
    x0, x1, y0, y1 = xt[0], xt[-1], yt[0], yt[-1]
    px = lambda x: L + (x - x0) / (x1 - x0 or 1) * (W - L - R)          # noqa: E731
    py = lambda y: T + (y1 - y) / (y1 - y0 or 1) * (H - T - B)          # noqa: E731
    out = ['<div class="legend">' + "".join(
        f'<span class="key"><svg width="18" height="8" aria-hidden="true"><line x1="1" y1="4" x2="17" y2="4" '
        f'stroke="{c}" stroke-width="2" stroke-linecap="round"/></svg>{html.escape(name)}</span>'
        for _, name, c in SERIES) + "</div>"]
    svg = [f'<svg id="loss-chart" class="chart" viewBox="0 0 {W} {H}" role="img" tabindex="0" '
           f'aria-label="Train and validation loss by step; the table below holds every point">']
    for y in yt:
        svg.append(f'<line class="grid" x1="{L}" x2="{W - R}" y1="{py(y):.1f}" y2="{py(y):.1f}"/>'
                   f'<text class="tick" x="{L - 8}" y="{py(y) + 4:.1f}" text-anchor="end">{_num(y)}</text>')
    for x in xt:
        svg.append(f'<text class="tick" x="{px(x):.1f}" y="{H - B + 18}" text-anchor="middle">{_num(x)}</text>')
    svg.append(f'<line class="axis" x1="{L}" x2="{W - R}" y1="{H - B}" y2="{H - B}"/>')
    ends = []
    for key, name, color in SERIES:
        pts = [(px(p["step"]), py(p[key])) for p in points if p.get(key) is not None]
        if not pts:
            continue
        svg.append(f'<polyline class="line" stroke="{color}" points="'
                   + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + '"/>')
        last = [p for p in points if p.get(key) is not None][-1]
        ends.append((pts[-1], name, last[key], color))
    for (ex, ey), _, _, color in ends:
        svg.append(f'<circle class="end" cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{color}"/>')
    if len(ends) < 2 or abs(ends[0][0][1] - ends[1][0][1]) >= 16:           # labels only where the ends sit apart
        for (ex, ey), name, v, _ in ends:
            svg.append(f'<text class="endlabel" x="{ex + 10:.1f}" y="{ey + 4:.1f}">{html.escape(name.split()[0])} '
                       f'{_num(round(v, 2))}</text>')
    svg.append(f'<line id="cross" class="cross" x1="0" x2="0" y1="{T}" y2="{H - B}" visibility="hidden"/>'
               f'<rect id="loss-hit" x="{L}" y="{T}" width="{W - L - R}" height="{H - T - B}" fill="transparent"/>'
               "</svg>")
    out.append('<div class="plot">' + "".join(svg) + '<div id="tip" class="tip" hidden></div></div>')
    data = {"x": [round(px(p["step"]), 1) for p in points], "w": W,
            "rows": [[p["step"], p.get("train"), p.get("val")] for p in points]}
    out.append('<script type="application/json" id="loss-data">'
               + json.dumps(data).replace("</", "<\\/") + "</script>")
    rows = "".join(f"<tr><td>{p['step']:,}</td><td>{_cell(p.get('train'))}</td><td>{_cell(p.get('val'))}</td></tr>"
                   for p in reversed(points))
    out.append('<details class="table" data-key="table"><summary>Table view (every point, newest first)</summary><div class="scroll" tabindex="0" role="region" aria-label="Loss by step, every point"><table><thead><tr>'
               '<th>Step</th><th>Train loss</th><th>Validation loss</th></tr></thead><tbody>' + rows
               + "</tbody></table></div></details>")
    return "".join(out)


def _cell(v) -> str:
    return "—" if v is None else f"{v:.3f}"
