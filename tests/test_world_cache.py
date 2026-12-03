"""Order 0092, step 9 (CB_WORLD_CACHE=1): the built wiki world kept on disk. Off, nothing is written; on, the first
build is kept and the next reads it back -- the same facts, the same lookups; a changed source builds afresh; a file
that does not read back is moved aside and the world built as before."""
from __future__ import annotations

import os
import time

import pyarrow as pa
import pyarrow.parquet as pq

from cubbyllm.worlds import wikikg, world_cache


def write(path, rows):
    pq.write_table(pa.table({"subject": [r[0] for r in rows], "relation": [r[1] for r in rows],
                             "object": [r[2] for r in rows]}), path)


ROWS = [("AdaLovelace", "BORN_IN", "London"), ("London", "LOCATED_IN", "England"), ("AlanTuring", "BORN_IN", "London")]


def test_off_nothing_is_kept(monkeypatch, tmp_path):
    monkeypatch.delenv("CB_WORLD_CACHE", raising=False)
    src = tmp_path / "t.parquet"; write(src, ROWS)
    wikikg.wiki_world(str(src))
    assert not list(tmp_path.glob("_world_*"))


def test_on_kept_then_read_back_the_same_and_a_changed_source_builds_afresh(monkeypatch, tmp_path):
    monkeypatch.setenv("CB_WORLD_CACHE", "1")
    src = tmp_path / "t.parquet"; write(src, ROWS)
    built = wikikg.wiki_world(str(src))
    kept = list(tmp_path.glob("_world_wiki_*.pkl"))
    assert len(kept) == 1
    back = wikikg.wiki_world(str(src))
    assert back.texts == built.texts and len(back.index) == len(built.index)
    assert back("where was ada lovelace born", 3) == built("where was ada lovelace born", 3)
    assert back.index.about("london") == built.index.about("london") and back.index.relations() == built.index.relations()
    time.sleep(0.01); write(src, ROWS[:2]); os.utime(src)
    fresh = wikikg.wiki_world(str(src))
    assert len(fresh.texts) < len(built.texts) and len(list(tmp_path.glob("_world_wiki_*.pkl"))) == 2


def test_a_file_that_does_not_read_back_is_moved_aside(monkeypatch, tmp_path):
    monkeypatch.setenv("CB_WORLD_CACHE", "1")
    src = tmp_path / "t.parquet"; write(src, ROWS)
    built = wikikg.wiki_world(str(src))
    kept = next(tmp_path.glob("_world_wiki_*.pkl"))
    kept.write_bytes(b"torn")
    again = wikikg.wiki_world(str(src))
    assert again.texts == built.texts and list(tmp_path.glob("_world_wiki_*.bad"))
    assert world_cache.on()


def test_a_named_folder_keeps_it_there_not_beside_the_data(monkeypatch, tmp_path):
    src = tmp_path / "data" / "t.parquet"; src.parent.mkdir(); write(src, ROWS)
    monkeypatch.setenv("CB_WORLD_CACHE", str(tmp_path / "kept"))
    wikikg.wiki_world(str(src)); wikikg.wiki_world(str(src))
    assert len(list((tmp_path / "kept").glob("_world_wiki_*.pkl"))) == 1 and not list(src.parent.glob("_world_*"))
    monkeypatch.setenv("CB_WORLD_CACHE", "0")
    assert not world_cache.on()
