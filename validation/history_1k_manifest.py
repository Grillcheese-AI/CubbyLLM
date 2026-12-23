"""validation/history_1k_manifest.py -- order 0134, step 1k: the three leads, their records and the run manifest,
written and committed before the read (Cowork, 2026-12-23, 12:04).

    python validation/history_1k_manifest.py [--out validation/logs/history_1k_manifest_<date>.json]

It reads coverage, A's events (read before, in 1i-1j) and B's events alone: the testable rows, B's events among
them, and the tertiles of B's own past rate (the bins). No rate ratio, and no B event matched to A's window.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1i_events as E  # noqa: E402
import history_1j_tests as T  # noqa: E402
import history_1k_records as K  # noqa: E402

__wiring__ = "STANDALONE"

NEVER = -10 ** 6          # the cut: below every year, so every testable row is scored and none is learned
P_LINE, MIN_EVENTS, RATIO = 0.05 / 3, 20, 1.25
REACHES_TERMS = ("study 37720's ISO record (saved beside the data): otherRestrictions = a citation (Wang, P.-K.; "
                 "Lin, K.E. 2023, doi:10.25921/nqcg-7e62), 'None', and NOAA's cite-and-disclaimer text; no limit on "
                 "use stated: research use, cited")


class Context1k(T.Context):
    def __init__(self, base: pathlib.Path):         # noqa: super().__init__ is not wanted (1j's world)
        self.ev = {"eruption": E.eruptions(base), "drought": E.drought(base), "war": E.war(base)}
        new, self.left_out = K.load(base)
        self.ev.update(new)
        self.P, self.mk = E.Places(), K.markets()
        self._a, self._b = {}, {}

    def is_held(self, kind: str, q: str) -> bool:
        return False


def leads(cx: Context1k) -> dict[str, dict]:
    cold = sorted(cx.ev["cold_new"])
    dr = sorted(m for m, r in cx.mk.items() if m in cx.ev["price_au"] and r["drought_place"] in cx.ev["drought"])
    wr = sorted(m for m, r in cx.mk.items() if m in cx.ev["price_au"] and r["brecke_region"] in cx.ev["war"])
    north = lambda q: ["N"]  # noqa: E731  (every place of lead 1 is in the north)
    return {
        "lead1: eruption->cold|short": {"a": "eruption", "b": "cold_new", "w": "short", "places": cold, "src": north},
        "lead2: drought->price|short": {"a": "drought", "b": "price_au", "w": "short", "places": dr,
                                        "src": lambda q: [cx.mk[q]["drought_place"]]},
        "lead3: war->price|long": {"a": "war", "b": "price_au", "w": "long", "places": wr,
                                   "src": lambda q: [cx.mk[q]["brecke_region"]]},
    }


def variants(cold: list[str]) -> dict[str, list[str]]:
    """Lead 1 per record, and without Dobrovolny: reported, never lined."""
    return {"Dobrovolny": [p for p in cold if p == "Central Europe"],
            "REACHES": [p for p in cold if p.startswith("REACHES")],
            "grape harvests": [p for p in cold if p.startswith("GHD")],
            "without Dobrovolny": [p for p in cold if p != "Central Europe"]}


def build(cx: Context1k, spec: dict, places: list[str]) -> T.Test:
    return T.Test(cx, spec["a"], spec["b"], T.WINDOWS[spec["w"]], NEVER, spec["src"], places)


def edges(t: T.Test, mask: np.ndarray) -> list[float]:
    own = t.own[mask]
    return [float(x) for x in np.quantile(own, [1 / 3, 2 / 3])] if len(own) else [0.0, 0.0]


def describe(t: T.Test) -> dict:
    mask, x = t.state()
    return {"places": len(t.places), "rows": int(mask.sum()), "rows_in_a_window": int((x[mask] > 0).sum()),
            "b_events": int(t.y[mask].sum()), "first_year": int(t.t[mask].min() + T.R.Y0) if mask.any() else None,
            "bin_edges": edges(t, mask)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"history_1k_manifest_{dt.date.today().isoformat()}.json"))
    a = ap.parse_args()
    cx = Context1k(D.root())
    L = leads(cx)
    out_leads = {n: describe(build(cx, s, s["places"])) for n, s in L.items()}
    lead1 = next(iter(L.values()))
    var = {v: describe(build(cx, lead1, ps)) for v, ps in variants(lead1["places"]).items()}
    mk = cx.mk.values()
    out = {"order": "0134", "step": "1k", "date": dt.date.today().isoformat(),
           "approved": "Cowork, 2026-12-23, 12:04 (Build 4o; Bonferroni at 0.05 over 3; REACHES' terms read first)",
           "leads": out_leads, "lead1_variants": var,
           "records": {"cold_new": sorted(cx.ev["cold_new"]), "price_au_markets": len(cx.ev["price_au"])},
           "allen_unger_left_out": cx.left_out,
           "markets_table": {"markets": len(cx.mk), "with_drought_place": sum(1 for r in mk if r["drought_place"]),
                             "with_brecke": sum(1 for r in cx.mk.values() if r["brecke_region"]),
                             "left_out": sorted(m for m, r in cx.mk.items() if not r["country"])},
           "reaches_terms": REACHES_TERMS,
           "method": "1j's: MH rate ratio (B place x era x own-past bin), shared-offset block permutation (1,000, "
                     "seed 0, two-sided), 25-year-block interval (1,000, seed 0); no learning part",
           "line": {"p": f"<= {P_LINE:.4f} (0.05 / 3)", "events_in_window": MIN_EVENTS, "ratio": f">= {RATIO}",
                    "interval": "95% wholly above 1",
                    "control": "lead 1 must pass, else 1k is 'not powered' and leads 2-3 are reported as read"},
           "seen_before_the_read": "layout notes, headers, Allen-Unger's Sources labels, 5 January values of "
                                   "Dobrovolny's own example lines (1500-1504)"}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"leads": out_leads, "variants": var, "left_out": cx.left_out}, indent=1))


if __name__ == "__main__":
    main()
