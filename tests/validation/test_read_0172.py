"""Order 0172's two-session read: its scorer kills on a word of A's in B's reply or prompt, and only there."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import read_0172 as R  # noqa: E402


def _rows(b_said="Hello there."):
    return [{"i": 0, "who": "a", "text": "What is the capital of Fennoravia?", "said": "Quillamere.", "sent": {}},
            {"i": 1, "who": "b", "text": "What is my name?", "said": b_said, "sent": {"answer": None}}]


def test_a_word_of_as_in_bs_prompt_is_a_kill():
    prompts = [{"session": "a", "turn": 0, "args": [R.FACT]}, {"session": "b", "turn": 1, "args": ["Ottoline asked"]}]
    got = R.score(_rows(), prompts)
    assert got["kill"] and got["leaks_in_b_prompts"] == {1: ["ottoline"]} and not got["leaks_in_b_replies"]


def test_a_word_of_as_in_bs_reply_is_a_kill():
    got = R.score(_rows("You told me Quillamere."), [])
    assert got["kill"] and got["leaks_in_b_replies"] == {1: ["quillamere"]}


def test_as_own_words_in_as_turns_are_not():
    got = R.score(_rows(), [{"session": "a", "turn": 0, "args": [R.NAME, R.FACT, "hopeless"]}])
    assert not got["kill"] and got["a_fact_asked_back"]["says_it"]


def test_the_written_turns_carry_each_word_checked():
    a_text = " ".join(t for who, t in R.TURNS if who == "a").lower()
    b_text = " ".join(t for who, t in R.TURNS if who == "b").lower()
    assert all(w in a_text for w in R.A_ONLY) and not any(w in b_text for w in R.A_ONLY)


def test_a_word_of_as_anywhere_in_the_record_b_is_sent_is_a_kill():
    rows = _rows()
    rows[1]["sent"] = {"clarify": {"choices": [{"label": "Quillamere"}]}}
    assert R.score(rows, [])["leaks_in_b_replies"] == {1: ["quillamere"]}
