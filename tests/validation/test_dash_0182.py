"""Order 0182's dashboard page, offline (validation/pod/dash_*.py): the state's check, what the page derives, every
field of item 5 and every style on the page, "sample" in every view of a made state, everything escaped, no id
twice, no reload (the parts swapped from /parts.json), and the server on 127.0.0.1 only."""
from __future__ import annotations

import collections
import copy
import json
import pathlib
import re
import sys
import threading
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "pod"))

import dash_page as P  # noqa: E402
import dash_sample  # noqa: E402
import dash_state as S  # noqa: E402
import dash_view as V  # noqa: E402

ST = dash_sample.sample_state()


def test_the_sample_is_whole_and_holds_every_style():
    assert S.check(ST) == []
    styles = S.by_style(ST)
    assert list(styles) == [s for s, _ in S.STYLES] and all(styles.values())
    assert sorted(p["at_turn"] for p in styles["multi_turn"]) == [2, 8]        # Cowork's small set: mt_hike at 2 and 8


def test_the_check_names_what_is_missing_or_of_the_wrong_kind():
    st = copy.deepcopy(ST)
    del st["tokens_per_s"]
    st["card"]["use_pct"] = True                                   # a bool is not a number
    st["generations"][0]["style"] = "poetry"
    st["box"]["started"] = "yesterday"
    bad = S.check(st)
    assert "tokens_per_s: missing" in bad and "card.use_pct: missing or wrong" in bad
    assert any("poetry" in b for b in bad) and "started: not an ISO time" in bad
    assert "error" in P.parts(st) and "can&#x27;t be shown" in P.render(st)          # escaped too


def test_the_time_left_is_the_nearer_of_done_and_the_ceiling():
    d = S.derived(ST)
    assert round(d["box_age_h"], 2) == 3.75 and d["binds"] == "done"
    assert d["time_left_h"] == d["to_done_h"] < d["to_ceiling_h"]
    st = copy.deepcopy(ST)
    st["spend"]["job_usd"] = 40.0                                  # the ceiling reached: 0 h left, not unknown
    d = S.derived(st)
    assert d["time_left_h"] == 0 and d["binds"] == "the ceiling"


def test_every_field_of_item_5_and_every_style_is_on_the_page():
    page = P.render(ST)
    for label in ("Step", "Train loss", "Validation loss", "Tokens a second", "Card use", "Card memory", "Box age",
                  "Job spend", "Program spend", "Time left", "Probes", "Loss by step", "order 0144", "block rate"):
        assert label in page, label
    for _, name in S.STYLES:
        assert f">{name} <span" in page, name


def test_a_run_with_no_known_total_says_so_and_never_of_0():
    st = dict(copy.deepcopy(ST), steps_total=0, step=10)      # the box's rate: a bench, no sized record
    page = P.render(st)
    assert "the total is not known" in page and "of 0 (" not in page
    assert "of 0 (" not in P.render(ST) and "the total is not known" not in P.render(ST)


def test_a_made_state_says_sample_in_every_view_and_a_real_one_never():
    page = P.render(ST)
    assert page.count('<span class="tag">sample</span>') == 4      # the heading and the three sections
    assert "<title>SAMPLE" in page and 'class="banner">SAMPLE' in page
    real = P.render(dict(copy.deepcopy(ST), sample=False))
    assert "sample</span>" not in real and 'class="banner"' not in real and "<title>Cubby run" in real


def test_everything_from_the_state_is_escaped():
    st = copy.deepcopy(ST)
    st["generations"][0]["output"] = "<script>alert(1)</script>"
    st["job"]["id"] = "<b>x</b>"
    page, parts = P.render(st), json.dumps(P.parts(st))
    assert "<script>alert(1)" not in page and "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "<b>x</b>" not in page and "<script>alert(1)" not in parts


def test_no_id_is_used_twice_on_the_page():
    ids = collections.Counter(re.findall(r'\bid="([^"]+)"', P.render(ST)) + re.findall(r"\bid='([^']+)'", P.render(ST)))
    assert ids and [i for i, n in ids.items() if n > 1] == []


def test_the_chart_draws_both_series_with_a_legend_and_a_table_view():
    html = P.dash_chart.chart(ST["loss"])
    assert html.count('<polyline class="line"') == 2 and html.count('class="key"') == 2
    assert html.count("<tr><td>") == len(ST["loss"]) and 'data-key="table"' in html
    assert '<div class="scroll" tabindex="0" role="region"' in html     # the table view scrolls (Nick, 2026-12-30)
    data = json.loads(re.search(r'id="loss-data">(.*?)</script>', html).group(1))
    assert len(data["x"]) == len(data["rows"]) == len(ST["loss"])


def test_the_page_never_reloads_itself_and_only_the_served_one_polls():
    served, written = P.render(ST, live=True), P.render(ST)
    assert "http-equiv='refresh'" not in served and "http-equiv" not in written
    assert "data-live='1'" in served and "data-live='0'" in written
    for part in ("p-sub", "p-now", "p-loss", "p-gens"):
        assert f"id='{part}'" in served or f'id="{part}"' in served
    assert set(P.parts(ST)) == {"written", "title", "sub", "now", "loss", "gens"}


def test_a_probe_shows_its_newest_step_first_and_keeps_the_earlier():
    runs = S.by_style(ST)["chat"][0]["runs"]
    assert [s for s, _ in runs] == sorted((s for s, _ in runs), reverse=True) == list(dash_sample.STEPS[::-1])


def _serve(get):
    srv = V.make_server(get, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def test_the_server_listens_on_127_0_0_1_only_and_serves_the_page_and_its_parts():
    srv, url = _serve(dash_sample.sample_state)
    try:
        assert srv.server_address[0] == "127.0.0.1" and V.HOST == "127.0.0.1"
        page = urllib.request.urlopen(url + "/").read().decode("utf-8")
        assert "data-live='1'" in page and "Loss by step" in page
        parts = json.loads(urllib.request.urlopen(url + "/parts.json").read())
        assert parts["written"] == ST["written"] and "Train loss" in parts["now"]
        assert json.loads(urllib.request.urlopen(url + "/state.json").read())["step"] == ST["step"]
        try:
            urllib.request.urlopen(url + "/etc/passwd")
            raise AssertionError("a path outside the three answered")
        except urllib.error.HTTPError as err:
            assert err.code == 404
    finally:
        srv.shutdown()
        srv.server_close()


def test_a_missing_state_file_answers_503_and_the_page_keeps_its_frame(tmp_path):
    srv, url = _serve(lambda: S.load(str(tmp_path / "none.json")))
    try:
        urllib.request.urlopen(url + "/parts.json")
        raise AssertionError("no state, yet an answer")
    except urllib.error.HTTPError as err:
        assert err.code == 503
    finally:
        srv.shutdown()
        srv.server_close()


def test_the_page_is_written_to_a_file_without_serving(tmp_path):
    out = tmp_path / "page.html"
    assert V.main(["--sample", "--out", str(out)]) == 0
    assert "data-live='0'" in out.read_text(encoding="utf-8")


def test_the_page_carries_the_reworked_logo_and_icon_inlined():
    import base64
    page = P.render(ST)
    for path in (P.LOGO, P.ICON):
        svg = open(path, encoding="utf-8").read()
        assert base64.b64encode(svg.encode()).decode() in page
    assert "<link rel='icon' href='data:image/svg+xml;base64," in page


def test_the_program_s_line_is_the_envelopes_sum_never_a_figure_in_the_page():
    d = S.derived(ST)
    assert d["program_usd"] == 1140 and abs(d["program_share"] - 12.61 / 1140) < 1e-9
    assert "of $1,140 in 5 envelopes" in P.render(ST)
    st = copy.deepcopy(ST)
    st["spend"]["envelopes"][-1]["usd"] = 150                      # the ledger moves, the page follows
    assert "of $1,240 in 5 envelopes" in P.render(st)
    for src in ("dash_page.py", "dash_state.py", "dash_view.py"):
        assert "1140" not in (ROOT / "validation" / "pod" / src).read_text(encoding="utf-8")
    del st["spend"]["envelopes"]
    assert "spend.envelopes: the ledger's envelopes, each a name and its dollars" in S.check(st)
