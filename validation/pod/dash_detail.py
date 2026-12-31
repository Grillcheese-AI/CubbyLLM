"""The page's detail under the tiles (order 0182; Nick, 2026-12-31: the run's name, and "the details such as" the
trainer's own two lines): which run the numbers come from, its last step as the trainer prints it, and its last
validation by domain. Each is an optional key of the state (``run``, ``latest``, ``val_latest``, written by
``dash_box``); a state without them (an older box's) shows the page as before, with nothing here.
"""
from __future__ import annotations

from html import escape as e

__wiring__ = "WIRED"


def _num(v, fmt: str) -> str:
    return format(v, fmt) if isinstance(v, (int, float)) and not isinstance(v, bool) else "—"


def step_line(last: dict) -> str:
    """The trainer's step line, from its record: ``step 60 decay loss 7.532 lr 0.00e+00 gnorm 0.64 ...``."""
    mfu = last.get("mfu")
    return (f"step {last['step']:,}  {last.get('phase') or ''}  loss {_num(last.get('loss'), '.3f')}  "
            f"lr {_num(last.get('lr'), '.2e')}  gnorm {_num(last.get('gnorm'), '.2f')}  "
            f"{_num(last.get('tok_s'), ',.0f')} tok/s  MFU {_num(None if mfu is None else 100 * mfu, '.1f')}%  "
            f"{_num(None if last.get('tokens') is None else last['tokens'] / 1e9, '.3f')}B tok  "
            f"{_num(last.get('hours'), '.2f')} h  eta {_num(last.get('eta_h'), '.2f')} h")


def detail(st: dict) -> str:
    run, last, val = st.get("run"), st.get("latest"), st.get("val_latest")
    if not (run or last or val):
        return ""
    out = ['<div class="detail">']
    box_step = st.get("step")
    if run and last and isinstance(box_step, int) and last.get("step", 0) > box_step:
        out.append(f'<div class="sub">The box has moved on to its next run (step {box_step} above); the lines below '
                   f"are the run <b>{e(run)}</b>'s last record, put with its last slot at "
                   f"{e(st.get('latest_from') or '?')}. The new run's line comes with its first slot (every 30 minutes)."
                   "</div>")
    elif run:
        out.append(f'<div class="sub">The numbers above are from the run <b>{e(run)}</b>, the newest on the box that has '
                   "logged a step (a bench logs none)" + (
                       f"; the step line is the trainer's record put with its last slot, at {e(st['latest_from'])} "
                       "(every 30 minutes; live once the box runs the new code)" if st.get("latest_from") else "")
                   + ".</div>")
    if last:
        out.append(f'<pre class="line">{e(step_line(last))}</pre>')
    if val:
        doms = sorted((k, v) for k, v in (val.get("domains") or {}).items() if isinstance(v, (int, float)))
        out.append(f'<pre class="line">[val] step {val["step"]:,}  mix {_num(val.get("mix"), ".4f")}  '
                   f'copy {_num(val.get("copy"), ".3f")}</pre>')
        if doms:
            out.append('<table class="domains"><thead><tr><th>domain</th><th>validation loss</th></tr></thead><tbody>'
                       + "".join(f"<tr><td>{e(k)}</td><td>{v:.2f}</td></tr>" for k, v in doms) + "</tbody></table>")
    return "".join(out) + "</div>"
