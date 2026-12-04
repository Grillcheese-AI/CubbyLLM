"""Order 0095: the B2 book's parser and its items, on a made-up book (no line of the real one is in the repository)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "validation" / "builders"))

import b2_book as B  # noqa: E402
import b2_items as I  # noqa: E402
import build_b2_test as T  # noqa: E402

BOOK = """Contents
Unit 1. Grammar Habits and now
Unit 2. Vocabulary Weather
Unit 1. Grammar
Some rules here.
A. Circle the correct word or phrase.
1. Tom often walks/ is often walking to
work.
2. The ﬁsh smell/ smells bad today.
B. Choose the correct answer.
1. We ___ to the park yesterday.
A. go B. went C. going D. gone
2. Rain started.
A. at B. in C. on D. by
C. Complete using the words in the box.
since • for •
ago
1. I have lived here ___ 2010.
2. She left two days ___.
D. Rewrite the sentences.
1. Something to rewrite.
Units 1 and 2. Review 1
A. Choose the correct answer.
31. She ___ a book now.
A. reads B. is reading C. read D. has read
32. They ___ home late.
A. come B. came C. comes D. coming
Irregular verbs
go went gone
ANSWER KEY
Unit 1
A, B, C, D
Review 1
A, B
Unit 1
A
1. often walks
2. smells
B
1. B, 2. C
C
1. since
2. ago
D
1. anything
Review 1
A
31. B, 32.
B
"""


def test_the_book_and_its_key_join_a_review_counting_on_from_31():
    L = B.lines(BOOK)
    bk, ky = B.book(L), B.key(L)
    assert list(bk) == ["Unit 1", "Review 1"] and list(bk["Unit 1"]) == ["A", "B", "C", "D"]
    assert bk["Unit 1"]["A"]["items"][1] == "Tom often walks/ is often walking to work."      # wrapped, joined
    assert "fish" in bk["Unit 1"]["A"]["items"][2]                                           # the ligature undone
    assert bk["Unit 1"]["C"]["box"] == ["since", "for", "ago"]                               # a box over two lines
    assert ky["Unit 1"]["B"] == {1: "B", 2: "C"} and ky["Review 1"]["A"] == {31: "B", 32: "B"}
    assert list(bk["Review 1"]["A"]["items"]) == [31, 32]
    assert B.area(L)["Unit 1"] == "Grammar: Habits and now"


def test_the_scoreable_items_the_dropped_and_the_not_scored():
    items, c = T.build(B.lines(BOOK))
    got = {r["id"]: r["sentences"] for r in items}
    assert got["Unit 1/A/1"] == ["Tom often walks to work.", "Tom is often walking to work."]
    assert got["Unit 1/A/2"] == ["The fish smells bad today.", "The fish smell bad today."]
    assert got["Unit 1/B/1"][0] == "We went to the park yesterday." and len(got["Unit 1/B/1"]) == 4
    assert got["Unit 1/C/2"] == ["She left two days ago.", "She left two days since.", "She left two days for."]
    assert got["Review 1/A/31"][0] == "She is reading a book now."
    assert c["dropped"] == {"gap lost": 1} and "Unit 1/B/2" not in got                  # never guessed
    assert c["not_scored_by_task"] == {"Rewrite": 1}
    assert {r["chance"] for r in items if r["kind"] == "circle"} == {0.5}


def test_the_other_option_s_extent_is_read_by_rule_or_the_item_is_dropped():
    assert I.circle("Does the cat sleep/ Is the cat sleeping now?", "Is the cat sleeping")[0] == [
        "Is the cat sleeping now?", "Does the cat sleep now?"]
    assert I.circle("We don't run/ aren't running today.", "aren't running")[0] == [
        "We aren't running today.", "We don't run today."]
    assert I.circle("She had the cold/ a cold.", "a cold")[0] == ["She had a cold.", "She had the cold."]
    assert I.circle("The bus is leaving/ leaves at six.", "leaves") == "extent unclear"     # "is" theirs or ours?
    assert I.circle("I can/ could swim.", "can/ could") == "both options keyed right"
    assert I.circle("Pick a/ an/ the apple.", "an")[0] == ["Pick an apple.", "Pick a apple.", "Pick the apple."]


def test_a_passage_scores_the_gap_s_sentence_its_other_gaps_as_keyed():
    body = "Notes. I (1) ___ late and he (2) ___ angry. Then (3) ___ left."
    assert I.passage_sentence(body, 2, {1: "was", 3: "we"}) == "I was late and he ___ angry."
    text = "Dear Al, I (1) left/ had left home when he (2) came/ had come in. Bye."
    assert I.passage_circle(text, 2, {1: "had left", 2: "came"}) == [
        "Dear Al, I had left home when he came in.", "Dear Al, I had left home when he had come in."]
    assert I.passage_circle(text.replace("left/ had left", "ran/ had run"), 1, {1: "had run", 2: "came"}) == [
        "Dear Al, I had run home when he came in.", "Dear Al, I ran home when he came in."]   # irregular forms
    assert I.circle("We left during half time/ the break.", "the break") == "extent unclear"   # never guessed


def test_the_book_is_held_out_by_name_and_by_its_bytes_renamed(tmp_path):
    import hashlib
    import held_out as H
    f = tmp_path / "renamed.txt"
    f.write_bytes(b"made-up bytes")
    assert H.held_out(str(tmp_path / "Destination B2 copy.txt"), by_bytes=False) == "b2-book"
    assert H.held_out(str(f)) is None
    H.HELD_OUT["b2-book"]["sha256"].append(hashlib.sha256(b"made-up bytes").hexdigest())
    try:
        assert H.held_out(str(f)) == "b2-book" and H.scan([str(tmp_path / "*.txt")]) == [(str(f), "b2-book")]
    finally:
        H.HELD_OUT["b2-book"]["sha256"].pop()
