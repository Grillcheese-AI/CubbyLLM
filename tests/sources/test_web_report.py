"""Order 0093, the read: a claim (a sentence's names, numbers and dates, about the question's subject) is KEPT only when
two independent sites state it, HELD on one site, held on a mirror of it, held when two sites copied one text; an
archive is no witness; an outlet's name is never a claim's name; at most five pages are read."""
from __future__ import annotations

from cubbyllm.sources import web_report as W
from cubbyllm.sources.web_search import Hit

Q = "tell me about the million satellites elon musk wants to launch"


def run(pages: dict, question=Q, **kw):
    hits = [Hit(url, "", "") for url in pages]
    asked = []

    def search(q, recent):
        asked.append((q, recent))
        return hits

    got = W.read(question, search, lambda url: {"text": pages[url]} if pages[url] else None, **kw)
    return got, asked


A = "SpaceX has asked the FCC for permission to launch up to one million satellites, Elon Musk said."
B = "In a filing with the FCC, SpaceX sought approval for 1,000,000 satellites to launch over the next decade."


def test_two_independent_sites_keep_a_claim_and_the_query_is_the_content_words():
    got, asked = run({"https://www.example-news.com/a": A, "https://spacefacts.org/b": B})
    assert asked == [("million satellites elon musk launch", False)]
    kept = got["kept"]
    assert kept and kept[0]["names"] == ["fcc", "spacex"] and kept[0]["numbers"] == ["1000000"]
    assert kept[0]["witnesses"] == 2 and set(kept[0]["by_site"]) == {"example-news.com", "spacefacts.org"}


def test_one_site_or_a_mirror_of_it_holds_the_claim():
    got, _ = run({"https://www.example-news.com/a": A})
    assert got["kept"] == [] and got["held"] and got["held"][0]["numbers"] == ["1000000"]
    got, _ = run({"https://en.wikipedia.org/wiki/X": A, "https://www.wikiwand.com/en/X": B})
    assert got["kept"] == []                                   # one witness: the Wikipedia family folded


def test_two_sites_that_copied_one_text_count_once_and_an_archive_is_no_witness():
    copied = A + " The constellation would dwarf every network now in orbit around the planet."
    got, _ = run({"https://www.example-news.com/a": copied, "https://reposter.net/b": copied})
    assert got["kept"] == [] and got["held"][0]["witnesses"] == 1
    got, _ = run({"https://www.example-news.com/a": A, "https://web.archive.org/web/1/x": B})
    assert got["kept"] == [] and got["pages"][1]["why"] == "not a witness"


def test_an_outlet_is_never_a_claims_name_and_a_sentence_off_the_subject_is_no_claim():
    a = "Reuters reported that SpaceX asked the FCC to launch one million satellites, Elon Musk confirmed."
    b = "SpaceX told the FCC it wants one million satellites to launch, according to the Associated Press."
    off = "The weather in Lima was mild on Tuesday, with 22 degrees."
    got, _ = run({"https://www.reuters.com/a": a + " " + off, "https://apnews.com/b": b})
    names = {n for c in got["kept"] + got["held"] for n in c["names"]}
    assert "reuters" not in names and "associated press" not in names and "lima" not in names
    assert got["kept"] and got["kept"][0]["numbers"] == ["1000000"]


def test_numbers_and_dates_are_canonical_and_at_most_five_pages_are_read():
    nums, _ = W.numbers("On November 28, 2026 it said 45% of 1,000,000 cost $2.5 billion; 28 Nov 2026; 3 m away.")
    assert nums == {"2026-11-28", "45%", "1000000", "2500000000", "3"}
    pages = {f"https://site{i}.com/p": A for i in range(8)}
    got, _ = run(pages)
    assert got["pages_read"] == 5 and sum(p["read"] for p in got["pages"]) == 5


def test_a_question_with_a_name_needs_the_name_in_the_sentence():
    s = W.subject_of("What did Nvidia announce this week?")
    assert s["names"] == ["nvidia"] and W.query("What did Nvidia announce this week?") == "nvidia"
    assert W.names_subject("Nvidia unveiled 3 chips.", s) and not W.names_subject("AMD unveiled 3 chips.", s)
