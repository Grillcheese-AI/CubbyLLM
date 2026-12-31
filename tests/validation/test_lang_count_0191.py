"""Order 0191's language reader: made lines in each language, and the shares of a window's tokens."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from validation.lang_count_0191 import lang_of, parts, share  # noqa: E402


def test_each_language_by_its_function_words():
    assert lang_of("The history of the town is told in the records that were kept by the church.") == "en"
    assert lang_of("La ville a été fondée par les moines et elle est restée dans leurs mains pendant des siècles.") == "fr"
    assert lang_of("La ciudad fue fundada por los monjes y es una de las más antiguas del país.") == "other"
    assert lang_of("Die Stadt ist nicht alt und wird von den Mönchen mit der Kirche verwaltet.") == "other"


def test_code_numbers_and_short_lines_are_other():
    assert lang_of("for (i = 0; i < n; i++) { x[i] = y[i] * 2; }") == "other"
    assert lang_of("1914 1918 1939 1945 | 12.5 | 3,400") == "other"
    assert lang_of("the town") == "other"


def test_parts_count_characters_by_line():
    en = "The town was built by the monks and it is one of the oldest in the land."
    fr = "La ville a été fondée par les moines et elle est une des plus anciennes."
    p = parts(en + "\n\n" + fr + "\nx = 1")
    assert p == {"en": len(en), "fr": len(fr), "other": len("x = 1")}


def test_share_splits_the_tokens_by_characters():
    en = "The town was built by the monks and it is one of the oldest in the land."
    fr = "La ville a été fondée par les moines et elle est une des plus anciennes."
    s = share(100, en + "\n" + fr)
    assert abs(sum(s.values()) - 100) < 1e-9
    assert abs(s["en"] - 100 * len(en) / (len(en) + len(fr))) < 1e-9
    assert share(7, "") == {"en": 0.0, "fr": 0.0, "other": 7.0}


def test_a_line_it_cannot_tell_takes_its_texts_language():
    fr = "La ville a été fondée par les moines et elle est une des plus anciennes."
    p = parts("Chapitre trois\n" + fr)
    assert p == {"en": 0, "fr": len("Chapitre trois") + len(fr), "other": 0}
    assert parts("Chapter three") == {"en": 0, "fr": 0, "other": len("Chapter three")}
    code = "x[i] = y[i] * 2; // {}"
    assert parts(fr + "\n" + code)["other"] == len(code)
