"""The fast-word encoder keeps an unseen word's signal code as its k indices, with the same codes bit for bit.

Found 2026-12-24 (order 0146's count): the cache held each unseen word's dense k*l float32 vector, 40 KB at 80 x 128,
so a million labels held about 20 GB. These tests pin the codes against the dense sum the encoder used to do.
"""
import numpy as np

from cubbyllm.worlds import fast_words as fw

K, L = 16, 32
WORDS = ["paris", "france", "capital"]


def _enc():
    vec = np.stack([fw.signal_code(w, K, L) * 0.5 + fw.signal_code(w + "x", K, L) * 0.5 for w in WORDS])
    return fw.FastWordEncoder(WORDS, vec.astype(np.float32), {"paris": 3.0, "france": 2.0, "capital": 1.5}, 4.0, K, L)


def _dense(enc, text):
    acc = np.zeros(K * L, dtype=np.float64)
    for w in fw.split_words(text):
        v = enc._vec.get(w)
        v = fw.signal_code(w, K, L) if v is None else v
        acc += enc._idf.get(w, enc.default_idf) * v.astype(np.float64)
    return acc.reshape(K, L).astype(np.float32)


TEXTS = ["Paris is the capital of France", "Ngerulmud Koror Palau", "zyxwv qwerty Paris", "a b", "Lys-lez-Lannoy"]


def test_the_codes_equal_the_dense_sum_bit_for_bit():
    enc = _enc()
    for _ in range(2):                                   # the second pass reads the cache
        for t in TEXTS:
            assert np.array_equal(enc.encode(t), _dense(enc, t)), t


def test_the_cache_keeps_k_indices_a_word():
    enc = _enc()
    enc.encode("Ngerulmud Koror Palau zyxwv")
    assert set(enc._sig_cache) == {"ngerulmud", "koror", "palau", "zyxwv"}
    for at in enc._sig_cache.values():
        assert at.dtype == np.int32 and at.shape == (K,) and at.nbytes == 4 * K


def test_a_full_cache_is_cleared_and_the_codes_stay(monkeypatch):
    monkeypatch.setattr(fw, "SIG_KEPT", 2)
    enc = _enc()
    for t in TEXTS * 2:
        assert np.array_equal(enc.encode(t), _dense(enc, t)), t
        assert len(enc._sig_cache) <= 2 + len(fw.split_words(t))
