"""The page's detail (``dash_detail``, ``dash_box.from_metrics``'s ``latest`` and ``val_latest``, ``run_name``): which
run the numbers come from, the trainer's step line, and the validation by domain (Nick, 2026-12-31: "add the details
such as" the trainer's two lines). An older state without them shows the page as before."""
from __future__ import annotations

import copy
import pathlib
import sys

POD = pathlib.Path(__file__).resolve().parents[2] / "validation" / "pod"
sys.path.insert(0, str(POD))

import dash_box as B  # noqa: E402
import dash_detail as DD  # noqa: E402
import dash_page as P  # noqa: E402
import dash_sample  # noqa: E402
import dash_state as S  # noqa: E402

ROWS = [{"event": "sized", "steps": 100},
        {"step": 50, "loss": 7.9, "lr": 1e-4, "gnorm": 0.7, "tok_s": 3000.0, "tokens": 6.5e6, "hours": 0.40, "phase": "stable"},
        {"step": 60, "loss": 7.5317, "lr": 0.0, "gnorm": 0.64, "tok_s": 3429.0, "tokens": 7.9e6, "hours": 0.54,
         "phase": "decay", "mfu": 0.04},
        {"step": 60, "val": {"_mix": 7.4659, "_copy": 11.81, "arxiv": 8.26, "books": 7.42, "plans": 6.43}}]


def test_the_board_takes_the_last_step_and_the_last_validation_with_its_domains():
    m = B.from_metrics(ROWS)
    last, val = m["latest"], m["val_latest"]
    assert last["step"] == 60 and last["phase"] == "decay" and last["gnorm"] == 0.64 and last["mfu"] == 0.04
    assert last["eta_h"] == 0.56            # not in the record: 40 steps left at 10 steps a 0.14 h, from the pace
    assert val == {"step": 60, "mix": 7.4659, "copy": 11.81, "domains": {"arxiv": 8.26, "books": 7.42, "plans": 6.43}}
    assert "latest" not in B.from_metrics([]) and "val_latest" not in B.from_metrics(ROWS[:3])


def test_the_run_is_named_from_its_metrics_file():
    assert B.run_name("/w/runs/pair_tied/k0144_pair_tied_metrics.jsonl") == "pair_tied"
    assert B.run_name("/w/runs/x/other_metrics.jsonl") == "other" and B.run_name(None) == ""


def test_the_page_shows_the_run_the_trainers_line_and_each_domain():
    st = dict(copy.deepcopy(dash_sample.sample_state()), run="resume_fallback", **{k: v for k, v in B.from_metrics(ROWS).items()
                                                                           if k in ("latest", "val_latest")})
    assert S.check(st) == []
    page = P.render(st)
    assert "resume_fallback" in page
    assert ("step 60  decay  loss 7.532  lr 0.00e+00  gnorm 0.64  3,429 tok/s  MFU 4.0%  0.008B tok  0.54 h  eta"
            in page)
    assert "[val] step 60  mix 7.4659  copy 11.810" in page and "<td>plans</td><td>6.43</td>" in page


def test_an_older_state_shows_no_detail_and_a_bad_one_is_named():
    st = dash_sample.sample_state()
    assert DD.detail(st) == "" and 'class="detail"' not in P.render(st)
    assert "run: not str" in S.check(dict(st, run=3)) and "latest: a record with its step" in S.check(dict(st, latest={}))


def test_a_missing_field_in_the_step_record_is_a_dash_not_an_error():
    assert "MFU —%" in DD.step_line({"step": 5, "loss": 1.0}) and "lr —" in DD.step_line({"step": 5})
