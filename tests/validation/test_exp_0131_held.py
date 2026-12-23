"""Order 0131's held read: the decoder is fitted on the ElevenLabs voices alone and tested on Nick's takes alone."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

pytest.importorskip("sklearn")
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0131_hearing as H  # noqa: E402


def _data(nick_rule: int):
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 3)).astype(np.float32)
    spk = np.array(["alice"] * 100 + ["bob"] * 100 + ["nick"] * 200)
    y = np.where(X[:, 0] > 0, "vowel", "stop").astype(object)
    nick = spk == "nick"
    y[nick] = np.where(nick_rule * X[nick, 0] > 0, "vowel", "stop")
    take = np.where(nick, np.where(np.arange(400) % 2, "nick_take1", "nick_take2"), "dev")
    return {"stg": X, "a1": X, "fb": X}, y, spk, take


def test_the_held_decoder_is_tested_on_nick_alone():
    out = H.decode_held(*_data(+1))
    assert out["stg"] >= 0.95 and out["fitted_on_phones"] == 200 and out["tested_on_phones"] == 200
    assert set(out["stg_by_take"]) == {"nick_take1", "nick_take2"}


def test_the_held_decoder_never_sees_nick_in_its_fit():
    # Nick's labels follow the reverse rule, as many rows as the development's: a fit that saw them could not
    # score near 0 on them; one fitted on the development alone gets every one of them wrong
    assert H.decode_held(*_data(-1))["stg"] <= 0.05
