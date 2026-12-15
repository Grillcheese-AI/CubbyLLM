"""Order 0134, step 4's reader on its pinned sentences (``causes_pinned.jsonl``, English and French, written for the
test before the reader; labelled by meaning, CAMEO roots): 0 sentences with time words alone, negations or denials
read as causes; at least 90% of the stated causes read with the right direction and kinds; every party's claim keeps
its claimant. Off, nothing in Cubby reads causes."""
import collections
import json
import pathlib

from cubbyllm.cascades import causes
from cubbyllm.cascades.places import fold

ROOT = pathlib.Path(__file__).resolve().parents[2]
PINNED = [json.loads(x) for x in (pathlib.Path(__file__).parent / "causes_pinned.jsonl")
          .read_text(encoding="utf-8").splitlines() if x.strip()]


def _right(row) -> bool:
    got = causes.read(row["sentence"])
    if {(c.cause, c.effect) for c in got} != {(x["cause"], x["effect"]) for x in row["expect"]}:
        return False
    return all(fold(x["claimant"] or "") == fold(c.claimant or "") for x, c in zip(row["expect"], got))


def test_the_pinned_set_is_at_least_80_sentences_in_both_languages():
    groups = collections.Counter((r["group"], r["lang"]) for r in PINNED)
    assert len(PINNED) >= 80 and len({r["id"] for r in PINNED}) == len(PINNED)
    for g in ("cause", "claim", "time", "negation", "denial"):
        assert groups[(g, "en")] and groups[(g, "fr")], g


def test_no_time_word_negation_or_denial_is_read_as_a_cause():
    for r in PINNED:
        if r["group"] in ("time", "negation", "denial", "nokind"):
            assert causes.read(r["sentence"]) == [], r["id"]


def test_ninety_percent_of_stated_causes_read_with_direction_and_kinds():
    stated = [r for r in PINNED if r["group"] in ("cause", "claim")]
    right = sum(_right(r) for r in stated)
    assert right / len(stated) >= 0.9, f"{right} of {len(stated)}"


def test_every_claim_keeps_its_claimant_and_a_site_s_own_statement_has_none():
    for r in PINNED:
        got = causes.read(r["sentence"])
        if r["group"] == "claim":
            assert got and all(fold(c.claimant or "") == fold(r["expect"][0]["claimant"]) for c in got), r["id"]
        elif r["group"] == "cause":
            assert all(c.claimant is None for c in got), r["id"]


def test_the_cue_says_which_side_is_the_cause():
    a = causes.read("Police arrested dozens of protesters in response to the riots.")
    b = causes.read("The riots led to the arrests of dozens of protesters.")
    assert [(c.cause, c.effect) for c in a] == [(c.cause, c.effect) for c in b] == [("14", "17")]


def test_off_nothing_in_cubby_reads_causes(monkeypatch):
    monkeypatch.delenv("CB_CASCADE_CAUSES", raising=False)
    assert not causes.enabled()
    users = [p for p in (ROOT / "cubbyllm").rglob("*.py")
             if p.name != "causes.py" and ("cascades.causes" in (t := p.read_text(encoding="utf-8"))
                                           or "from .causes" in t or "import causes" in t)]
    assert users == []
