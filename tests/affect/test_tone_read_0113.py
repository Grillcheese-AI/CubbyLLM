"""Order 0113: the fast ``They seem:`` read (``cubbyllm/affect/tone_read.py``), on a small stand-in word table.

- The ear's part is the ear's own code (``Ear.code``) to float rounding.
- A row is the word half and the ear half side by side, each unit-normed, over sqrt 2.
- The read: the first label and its petal by ``LABEL_PETAL``; a second label only at half the first's probability or
  more; ``neutral`` alone when it leads and never a second label.
- A reader fit on other codes refuses to load.
- French turns go to the trunk behind it (none behind it: no read); the care path is handed the trunk's appraiser,
  and a plain appraiser reaches care unchanged (off: as before).
- ``signals`` lifts the drives exactly as ``ModelAppraiser.signals`` does for the same label and petal.
- ``install`` puts the fast reader in front of the chat's appraiser and keeps that one behind it.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from cubbyllm.affect.ear import Ear
from cubbyllm.affect.mood import LABEL_PETAL
from cubbyllm.affect.perception import ModelAppraiser
from cubbyllm.affect.tone_read import Codes, FastAppraiser, install, save
from cubbyllm.speech import care
from cubbyllm.worlds.fast_words import FastWordEncoder

LABELS = sorted(LABEL_PETAL)


def _enc():
    rng = np.random.default_rng(0)
    words = ["happy", "sad", "angry", "thanks", "the", "day"]
    V = rng.standard_normal((len(words), 32)).astype(np.float32)
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    return FastWordEncoder(words, V, {w: 1.0 + i for i, w in enumerate(words)}, 3.0, 4, 8)


@pytest.fixture(scope="module")
def codes():
    return Codes(_enc())


def _reader(tmp_path, codes, bias: dict, version=None):
    b = np.full(len(LABELS), -10.0, np.float32)
    for lab, v in bias.items():
        b[LABELS.index(lab)] = v
    save(str(tmp_path), np.zeros((len(LABELS), codes.dim), np.float32), b, LABELS, version or codes.version(), n_fit=0)
    return str(tmp_path)


@pytest.mark.parametrize("s", ["I am not happy today.", "thanks a lot!!", "", "C'est pas grave", "what a day"])
def test_the_ear_part_is_the_ears_code(codes, s):
    assert np.allclose(codes.ear_code(s), Ear().code(s), atol=1e-6)


def test_a_row_is_both_halves_unit_normed_over_sqrt2(codes):
    x = codes("The day was happy. Thanks!")
    assert x.shape == (codes.dim,) and x.dtype == np.float32
    assert math.isclose(float(np.linalg.norm(x[:codes.d])), 1 / math.sqrt(2), rel_tol=1e-4)
    assert math.isclose(float(np.linalg.norm(x[codes.d:])), 1 / math.sqrt(2), rel_tol=1e-4)


def test_first_label_petal_and_the_second_label_rule(tmp_path, codes):
    fa = FastAppraiser(path=_reader(tmp_path / "a", codes, {"anger": 2.0, "annoyance": 2.0 - math.log(1.9)}), codes=codes)
    r = fa.read("so angry", "en")
    assert (r["label"], r["petal"], r["labels"], r["reader"]) == ("anger", "anger", ["anger", "annoyance"], "fast")
    assert fa.last is r
    fa = FastAppraiser(path=_reader(tmp_path / "b", codes, {"anger": 2.0, "annoyance": 2.0 - math.log(2.1)}), codes=codes)
    assert fa.read("so angry", "en")["labels"] == ["anger"]
    fa = FastAppraiser(path=_reader(tmp_path / "c", codes, {"neutral": 2.0, "joy": 1.9}), codes=codes)
    assert (fa.read("ok", "en")["labels"], fa.last["petal"]) == (["neutral"], "calm")
    fa = FastAppraiser(path=_reader(tmp_path / "d", codes, {"joy": 2.0, "neutral": 1.9}), codes=codes)
    assert fa.read("yay", "en")["labels"] == ["joy"]


def test_a_reader_fit_on_other_codes_is_refused(tmp_path, codes):
    v = {**codes.version(), "word_table": "0" * 64}
    with pytest.raises(ValueError, match="word_table"):
        FastAppraiser(path=_reader(tmp_path, codes, {"joy": 1.0}, version=v), codes=codes)


class _Trunk:
    def __init__(self):
        self.calls = []

    def read(self, text, lang="en"):
        self.calls.append(lang)
        return {"label": "tristesse", "petal": "sadness", "raw": "tristesse — sadness"}


def test_french_goes_to_the_trunk_and_care_reads_the_trunk(tmp_path, codes, monkeypatch):
    path = _reader(tmp_path, codes, {"joy": 2.0})
    trunk = _Trunk()
    fa = FastAppraiser(fallback=trunk, path=path, codes=codes)
    assert fa.read("je suis triste", "fr")["reader"] == "trunk" and trunk.calls == ["fr"]
    assert FastAppraiser(path=path, codes=codes).read("je suis triste", "fr") == \
        {"label": None, "petal": None, "reader": "none"}
    seen = []
    monkeypatch.setattr(care, "level", lambda text, high, appraiser, lang: seen.append(appraiser) or care.NONE)

    class Chat:
        pass
    chat = Chat()
    chat.appraiser = fa
    care.turn_level(chat, "hello")
    chat.appraiser = trunk                               # off: a plain appraiser reaches care as before
    care.turn_level(chat, "hello")
    assert seen[0] is trunk and seen[1] is trunk


def test_signals_lift_the_drives_as_the_trunks_read_does(tmp_path, codes):
    class Emitter:
        def emit(self, prompt, **kw):
            return "sadness — sadness"
    fa = FastAppraiser(path=_reader(tmp_path, codes, {"sadness": 2.0}), codes=codes)
    ma = ModelAppraiser(Emitter(), facts={})
    text = "I lost my dog and nothing feels right"
    a, b = fa.signals(text, set()), ma.signals(text, set())
    assert a == b and a["emotion_label"] == "sadness" and a["petal"] == "sadness"


def test_install_keeps_the_chats_appraiser_behind(tmp_path, codes, monkeypatch):
    path = _reader(tmp_path, codes, {"joy": 2.0})
    monkeypatch.setattr("cubbyllm.affect.tone_read.Codes", lambda enc=None: codes)

    class Chat:
        appraiser = _Trunk()
    chat = Chat()
    trunk = chat.appraiser
    fa = install(chat, path=path)
    assert chat.appraiser is fa and fa.fallback is trunk and fa.care_reader is trunk and fa.backend == "numpy"
