"""Order 0173's acceptance set (`held_set_0173`): Cowork's held rows read only at the hash sent and kept byte for
byte; the controls added with no subject or id of a held row; the combined lines shuffled by the salt."""
from __future__ import annotations

import hashlib
import json
import pathlib
import random
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))

import held_set_0173 as H  # noqa: E402

HELD = ['{"id": "h1", "cls": "talk_hi_en", "lang": "en", "text": "Hey there"}',
        '{"id": "h2", "cls": "talk_hi_fr", "lang": "fr", "text": "Coucou  !"}']       # an odd space is kept as is


def _held(tmp_path) -> tuple[str, str]:
    p = tmp_path / "held.jsonl"
    p.write_bytes(("\n".join(HELD) + "\n").encode("utf-8"))
    return str(p), hashlib.sha256(p.read_bytes()).hexdigest()


def test_the_held_rows_are_read_only_at_the_hash_sent_and_kept_byte_for_byte(tmp_path):
    p, sha = _held(tmp_path)
    assert H.held_lines(p, sha) == HELD
    with pytest.raises(SystemExit):
        H.held_lines(p, "0" * 64)
    ctl = [{"id": "talk_pob_en_000", "cls": "talk_pob_en", "subj": "Ada Brook", "text": "Where was Ada Brook born?",
            "truth": ["Leeds"]}]
    got = H.combine(HELD, ctl, "s1")
    assert sorted(got) == sorted(HELD + [json.dumps(ctl[0], ensure_ascii=False)])
    want = HELD + [json.dumps(ctl[0], ensure_ascii=False)]
    random.Random("s1").shuffle(want)
    assert got == want                                                     # the salt's order, reproducible


def test_a_control_naming_a_held_subject_or_id_stops_the_build():
    with pytest.raises(SystemExit):
        H.combine(HELD, [{"id": "h1", "subj": "Zed Quill", "text": "x"}], "s")
    with pytest.raises(SystemExit):
        H.combine(HELD, [{"id": "c1", "subj": "there", "text": "x"}], "s")
