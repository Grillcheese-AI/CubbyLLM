"""Order 0144's two inventories (``validation/builders/conv_inventory_0144.py``, ``creative_inventory_0144.py``): the
people's turns are read apart from the models' turns, a set stored twice is counted once, OASST2 keeps its English and
French text only, and a Gutenberg text is classed by the death years of everyone named on it (a translator counts),
a file with no Gutenberg id or catalog row never passes as public domain."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))

import conv_inventory_0144 as CV  # noqa: E402
import creative_inventory_0144 as CR  # noqa: E402


def test_the_arenas_people_are_read_apart_from_the_models():
    r = {"text": "user: first question\nassistant: a model's answer\nover two lines\nuser: second\nassistant: more"}
    assert CV.user_side(r) == "first question\n\nsecond\n"
    assert "answer" not in CV.user_side(r) and "more" not in CV.user_side(r)


def test_oasst_keeps_english_and_french_and_drops_the_deleted():
    assert CV.oasst_en_fr({"text": "hi", "lang": "en", "deleted": False}) == "hi"
    assert CV.oasst_en_fr({"text": "salut", "lang": "fr", "deleted": False}) == "salut"
    assert CV.oasst_en_fr({"text": "hola", "lang": "es", "deleted": False}) == ""
    assert CV.oasst_en_fr({"text": "gone", "lang": "en", "deleted": True}) == ""


def test_a_chat_stored_twice_is_counted_once_and_labels_are_not_text():
    r = {"prompt": "write a chat", "completion": "User: hi", "messages": [{"role": "user", "content": "hi"}]}
    assert CV.messages_only(r) == "hi"
    assert list(CV.texts({"id": "x1", "role": "user", "text": "words", "valence": "0.2"})) == ["words"]


def test_the_catalogs_death_years_count_every_person_named():
    assert CR.people_died("Austen, Jane, 1775-1817") == [1817]
    assert CR.people_died("Hugo, Victor, 1802-1885; Wilbour, Charles E., 1833-1896 [Translator]") == [1885, 1896]
    assert CR.people_died("Shakespeare, William, 1564-1616; Smith, John, 1900-1975 [Editor]") == [1616, 1975]
    assert CR.people_died("Anonymous") == [None] and CR.people_died("Doe, Jane, 1880-") == [None]


def test_a_text_is_public_domain_only_by_gutenberg_and_its_peoples_dates(tmp_path):
    def meta(gid, died, free=True, subjects=()):
        (tmp_path / f"{gid}.txt").write_text("text")
        (tmp_path / f"{gid}_metadata.json").write_text(json.dumps(
            {"id": gid, "authors": [{"death_year": d} for d in died], "copyright": not free, "languages": ["en"],
             "subjects": list(subjects)}))
        return str(tmp_path / f"{gid}.txt")
    assert CR.describe(True, meta(1, [1817]), {})["tier"] == "before_1929"
    assert CR.describe(True, meta(2, [1817, 1950]), {})["tier"] == "pg_us_public"
    assert CR.describe(True, meta(3, [None]), {})["tier"] == "pg_us_public"
    assert CR.describe(True, meta(4, [1817], free=False), {})["tier"] == "copyright"
    (tmp_path / "A Screenplay.txt").write_text("INT. ROOM")
    assert CR.describe(True, str(tmp_path / "A Screenplay.txt"), {})["tier"] == "not_gutenberg"
    (tmp_path / "99.txt").write_text("text")
    assert CR.describe(True, str(tmp_path / "99.txt"), {})["tier"] == "not_gutenberg"     # an id with no row
    cat = {99: {"Authors": "Twain, Mark, 1835-1910", "Language": "en", "Subjects": "Boys -- Fiction"}}
    d = CR.describe(None, str(tmp_path / "99.txt"), cat)
    assert d["tier"] == "before_1929" and d["creative"] is True                         # unclassified, by subject
    assert CR.describe(None, meta(5, [1800], subjects=["Chemistry"]), {})["creative"] is False


def test_a_metadata_file_naming_its_authors_as_a_string_is_read_like_the_catalog(tmp_path):
    (tmp_path / "1500.txt").write_text("text")
    (tmp_path / "1500_metadata.json").write_text(json.dumps(
        {"id": 1500, "authors": "Shakespeare, William, 1564-1616",
         "licence": "Public domain in the USA; the Project Gutenberg License text is kept inside the file"}))
    d = CR.describe(True, str(tmp_path / "1500.txt"), {})
    assert d["tier"] == "before_1929" and d["lang"] == "en"
