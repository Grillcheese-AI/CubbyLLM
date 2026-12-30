"""Order 0134, step 1h: the readers place cells by reference, the effect's codes read as Cowork ruled, the shocks and
forecasts see nothing ahead of their year, and the line passes a planted pattern and refuses noise and shuffles."""
from __future__ import annotations

import pathlib
import sys
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import exp_history_0134_1h as R  # noqa: E402
import history_1h_data as D  # noqa: E402
import history_1h_score as S  # noqa: E402
import xlsx_cells  # noqa: E402

_WB = ('<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.'
       'openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="S" sheetId="1" r:id="rId1"/>'
       '</sheets></workbook>')
_RELS = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship '
         'Id="rId1" Target="worksheets/sheet1.xml" Type="x"/></Relationships>')
_SHEET = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
          '<row r="1"><c r="A1" t="inlineStr"><is><t>a</t></is></c><c r="B1" t="s"><v>0</v></c>'
          '<c r="C1" t="inlineStr"><is><t>c</t></is></c></row>'
          '<row r="2"><c r="A2"><v>1</v></c><c r="C2"><v>3</v></c></row></sheetData></worksheet>')
_SS = '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>b</t></si></sst>'


def test_cells_placed_by_reference(tmp_path: pathlib.Path):
    p = tmp_path / "t.xlsx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("xl/workbook.xml", _WB)
        z.writestr("xl/_rels/workbook.xml.rels", _RELS)
        z.writestr("xl/worksheets/sheet1.xml", _SHEET)
        z.writestr("xl/sharedStrings.xml", _SS)
    assert list(xlsx_cells.rows(p, "S")) == [{"a": "1", "b": "", "c": "3"}]   # B2 is empty: C2 stays under "c"
    assert xlsx_cells.grid(p, "S")[(1, 2)] == "3"


def test_effect_codes_as_ruled():
    assert D.status("IP", "A") == "present" and D.status("A", "P") == "present"
    assert D.status("IP", "A", strict=True) == "unknown"       # P alone: an inferred decline is not counted
    assert D.status("A", "A") == "absent"
    assert D.status("SU", "A") == "unknown" and D.status("", "") == "unknown"


def test_cold_years_see_nothing_ahead():
    s = {y: 0.0 + (0.1 if y % 2 else -0.1) for y in range(1000, 1200)}
    s[1150] = -2.0
    got = R.cold_years(s)
    assert 1150 in got
    later = {**s, **{y: -5.0 for y in range(1151, 1200)}}       # what comes after 1150 cannot change it
    assert (1150 in R.cold_years(later)) and all(y not in R.cold_years(later) for y in range(1000, 1150)
                                                if y not in got)


def test_war_years_region_and_floor():
    wars = [{"start": 1500, "region": "3", "deaths": 5000.0}, {"start": 1510, "region": "3", "deaths": None},
            {"start": 1200, "region": "3|4", "deaths": 2000.0}, {"start": 1520, "region": "5", "deaths": 9e4}]
    assert R.war_years(wars, "3", 1000) == {1500, 1200}
    assert R.war_years(wars, "4", 1000) == {1200}
    assert R.war_years(wars, "3", None) == {1500, 1510, 1200}


def test_panel_window_and_unknown():
    pol = {"a": {"start": 1400, "end": 1450}}
    panel, info = S.build(pol, {"a": [(1430, "present"), (1445, "unknown")]}, {"a": {1415}}, {"a": "r"}, w=20)
    yr = dict(zip(panel.year.tolist(), panel.y.tolist()))
    assert yr[1410] == 1 and yr[1429] == 1                       # 1430's onset is in their windows
    assert 1430 not in yr                                         # (1430, 1450] holds only 1445, unknown
    assert 1440 not in yr and info["left_unknown_years"] > 0          # only an unknown onset ahead: left out
    assert max(yr) == 1450 and panel.x[panel.year == 1415][0] == 1


def _planted(n_pol=40, seed=1, signal=True):
    rng = np.random.default_rng(seed)
    pol, ons, sh, cl = {}, {}, {}, {}
    for i in range(n_pol):
        pid = f"p{i}"
        pol[pid] = {"start": 900, "end": 1999}
        years = set(int(y) for y in rng.choice(np.arange(900, 1980), 25, replace=False))
        sh[pid], cl[pid] = years, f"r{i % 8}"
        if signal:
            ons[pid] = [(y + 5, "present") for y in sorted(years)[::2]]
        else:
            ons[pid] = [(int(y), "present") for y in rng.choice(np.arange(900, 1999), 12, replace=False)]
    return pol, ons, sh, cl


def test_forecast_uses_earlier_eras_only():
    pol, ons, sh, cl = _planted()
    p, _ = S.build(pol, ons, sh, cl)
    f1 = S.firings(p)
    y2 = p.y.copy()
    y2[p.era == 2] = 1 - y2[p.era == 2]                           # flip era 2's outcomes
    f2 = S.firings(S.Panel(p.polity, p.cluster, p.year, p.era, p.x, y2))
    m = f1["era"] == 2
    assert np.allclose(f1["f"][m], f2["f"][m])                    # era 2's forecast is unchanged


def test_line_passes_a_planted_pattern_and_its_shuffle_does_not():
    pol, ons, sh, cl = _planted()
    p, _ = S.build(pol, ons, sh, cl)
    r = S.read(p, boot=200)
    assert r["verdict"] == "passes", r
    sh_ = S.shuffled(p, draws=10, boot=100)
    assert sh_["timing_shown"] and sh_["passing"] < 5


def test_line_refuses_noise():
    pol, ons, sh, cl = _planted(signal=False)
    p, _ = S.build(pol, ons, sh, cl)
    assert S.read(p, boot=200)["verdict"] != "passes"


def test_block_bootstrap_by_cluster_is_wider_when_regions_differ():
    """Two regions, one where shocks precede onsets and one where they do not: resampling whole regions sees that
    the result rests on one region, so its lower end falls below the interval over polities (Kelly 2019)."""
    a = _planted(20, seed=1, signal=True)
    b = _planted(20, seed=2, signal=False)
    pol, ons, sh, cl = {}, {}, {}, {}
    for tag, (po, on, s, _), reg in (("a", a, "one"), ("b", b, "two")):
        for k in po:
            pol[tag + k], ons[tag + k], sh[tag + k], cl[tag + k] = po[k], on[k], s[k], reg
    p, _ = S.build(pol, ons, sh, cl)
    fi = S.firings(p)
    assert S.block_low(fi, "cluster", 300) < S.block_low(fi, "polity", 300)
