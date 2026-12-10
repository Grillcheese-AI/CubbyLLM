"""Order 0114: 0053's GIF on the card (grilly2's GIFNode) gives numpy's bits -- cubemind's recorded spikes, the held
timeline of afferent.Neurons, fastlearn's encoder -- and with CB_GIF_CARD unset, or a grilly without GIFNode, numpy
runs exactly as before. The card tests run where grilly2 with GIFNode imports (the Store Python with the `gif`
build); elsewhere they skip."""
import json
import pathlib

import numpy as np
import pytest

from cubbyllm.ops import grilly_gif as G
from cubbyllm.selfimprove.fastlearn import Encoder, Settings
from cubbyllm.selfimprove.gif import GIF, project
from cubbyllm.snn.afferent import Neurons

FIX = pathlib.Path(__file__).parents[1] / "fixtures" / "gif_cubemind_spikes.json"
card = pytest.mark.skipif(not G.available(), reason="no grilly2 with GIFNode here")


def test_off_the_flag_is_numpy(monkeypatch):
    monkeypatch.delenv("CB_GIF_CARD", raising=False)
    assert G.card() is None
    rng = np.random.default_rng(0)
    c = rng.normal(0, 2, (50, 64)).astype(np.float32)
    n = Neurons(Settings(neurons=64), offset=0.3)
    gif, state, want = GIF(L=16, tau=10.0, threshold=1.0, alpha=0.01), None, []
    for a in range(0, 50, 1024):                               # Neurons.run's own loop, written out
        sp, state = gif.run(np.repeat(c[a:a + 1024] + np.float32(0.3), 8, axis=0)[None], state)
        want.append(sp[0].reshape(-1, 8, 64).sum(1))
    assert np.array_equal(n.run(c), np.concatenate(want))


def test_a_grilly_without_gifnode_says_so_and_numpy_runs(monkeypatch, capsys):
    import sys
    monkeypatch.setenv("CB_GIF_CARD", "1")
    monkeypatch.setitem(sys.modules, "grilly.snn", None)       # an import that fails, as on grilly v1
    monkeypatch.setattr(G, "_WARNED", False)
    assert G.card() is None and G.card() is None
    assert capsys.readouterr().err.count("no GIFNode") == 1


@card
def test_cubeminds_recorded_spikes_on_the_card():
    for c in json.load(open(FIX))["cases"]:
        x = np.asarray(c["input"], np.float32) @ project(8, 16, c["seed"]).T
        spikes, (v, theta) = G.CardGIF(L=c["L"], tau=c["tau"], threshold=c["threshold"], alpha=c["alpha"]).run(x)
        assert np.array_equal(spikes, np.asarray(c["spikes"], np.float32))
        ref, (rv, rt) = GIF(L=c["L"], tau=c["tau"], threshold=c["threshold"], alpha=c["alpha"]).run(x)
        assert np.array_equal(v, rv) and np.array_equal(theta, rt)


@card
def test_the_held_timeline_and_the_encoder_are_numpys_bits(monkeypatch):
    rng = np.random.default_rng(1)
    c = rng.normal(0, 3, (300, 512)).astype(np.float32)
    s = Settings(neurons=512)
    monkeypatch.delenv("CB_GIF_CARD", raising=False)
    cpu = Neurons(s, offset=-0.2).run(c, chunk=64)
    enc = Encoder(32, s, seed=3)
    h = rng.normal(size=(40, 32)).astype(np.float32)
    e_cpu = enc(h)
    monkeypatch.setenv("CB_GIF_CARD", "1")
    assert np.array_equal(Neurons(s, offset=-0.2).run(c), cpu) and cpu.max() > 0
    assert np.array_equal(enc(h), e_cpu)
