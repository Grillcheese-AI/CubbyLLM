"""Order 0131, step 1's redo: the pangram's phones placed by ElevenLabs' character times (``exp_0131_measures``).

Pins: the letter map covers each word's letters in order, with the CMU fixture's 72 phones; a phone's span is its
letters' times (a split letter halves its time); trailing punctuation is no letter; a mismatch raises.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))

from exp_0131_measures import LETTERS, phones_by_chars, word_chars  # noqa: E402

SENTENCE = "That quick beige fox jumped in the air over each thin dog. Look out, I shout, for he's foiled you again, creating chaos."
COUNTS = [3, 4, 3, 4, 5, 2, 2, 2, 3, 2, 3, 3, 3, 2, 1, 3, 3, 3, 4, 2, 4, 7, 4]      # the CMU fixture's phones a word


def _alignment(step=0.01):
    chars = list(SENTENCE)
    return {"characters": chars, "start": [i * step for i in range(len(chars))],
            "end": [(i + 1) * step for i in range(len(chars))]}


def _fixture():
    words = [w.rstrip(".,") for w in SENTENCE.split()]
    return [{"word": w, "phones": ["AA1"] * n} for w, n in zip(words, COUNTS)]


def test_the_letter_map_covers_each_word_in_order_with_the_fixtures_72_phones():
    words = [w.rstrip(".,") for w in SENTENCE.split()]
    assert list(LETTERS) == words and sum(COUNTS) == 72
    for w, n in zip(words, COUNTS):
        spans = LETTERS[w]
        assert len(spans) == n
        assert spans[0][0] == 0 and spans[-1][1] == len(w)
        assert all(a < b for a, b in spans) and all(spans[i][1] == spans[i + 1][0] for i in range(n - 1))


def test_a_phone_spans_its_letters_times():
    ph = phones_by_chars(_alignment(), _fixture(), {"AA": "vowel"})
    assert len(ph) == 72
    assert (ph[0]["start"], round(ph[0]["end"], 6)) == (0.0, 0.02)            # "th" of "That": letters 0 and 1
    fox = [p for p in ph if p["word"] == "fox"]
    at = SENTENCE.index("fox") * 0.01
    assert [round(p["start"] - at, 6) for p in fox] == [0.0, 0.01, 0.02, 0.025]   # x split in half: K then S
    assert round(fox[-1]["end"] - at, 6) == 0.03


def test_trailing_punctuation_is_no_letter_and_a_mismatch_raises():
    words = word_chars(**{k: v for k, v in zip(("chars", "start", "end"), _alignment().values())})
    assert len(words) == 23 and len(words[11]) == 3                            # "dog." keeps d, o, g
    with pytest.raises(ValueError):
        phones_by_chars(_alignment(), _fixture()[:-1], {"AA": "vowel"})


def test_words_span_their_letters():
    from exp_0131_measures import words_by_chars
    fx = [{"word": w.rstrip(".,"), "phones": []} for w in SENTENCE.split()]
    ws = words_by_chars(_alignment(), fx)
    assert len(ws) == 23 and ws[0] == {"text": "That", "start": 0.0, "end": 0.04}
    at = SENTENCE.index("dog") * 0.01
    assert (round(ws[11]["start"] - at, 6), round(ws[11]["end"] - at, 6)) == (0.0, 0.03)      # "dog." ends at its g


def test_an_end_before_its_start_is_refused():
    from exp_0131_measures import word_chars
    with pytest.raises(ValueError):
        word_chars(list("ab c"), [0.0, 0.1, 0.2, 0.3], [0.1, 0.05, 0.1, 0.1])     # durations, not ends


def test_durations_are_made_absolute_and_anything_else_refused():
    from fetch_0131_alignments import absolute_ends
    start = [0.0, 0.15, 0.18, 0.21]
    assert absolute_ends(start, [0.15, 0.03, 0.03, 0.05]) == ([0.15, 0.18, 0.21, 0.26], "durations, made absolute here")
    assert absolute_ends(start, [0.15, 0.18, 0.21, 0.26])[1] == "end times"
    with pytest.raises(SystemExit):
        absolute_ends(start, [0.15, 0.01, 0.03, 0.05])
