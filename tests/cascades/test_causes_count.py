"""Order 0134, step 4 (item 12): a report counts as stating A's kind as B's cause only when a sentence of its article
says so through the cue list; menus and short lines are not read (validation/cascades_causes_0134.py)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import causes  # noqa: E402
import cascades_causes_0134 as cc  # noqa: E402

PAGE = ("Home\nWorld\nClashes in the north\n"
        "Clashes broke out in the northern district on Sunday in response to the protests over fuel prices.\n"
        "Officials said the fighting was due to the arrests of two local leaders earlier that week. More follows.\n"
        "The talks resumed in the capital on Monday after a week of meetings between the two delegations.")


def test_only_paragraph_lines_are_read_and_split_into_sentences():
    s = cc.sentences(PAGE)
    assert len(s) == 4 and s[2] == "More follows."
    assert not any(x in ("Home", "World", "Clashes in the north") for x in s)


def test_a_report_states_a_s_kind_another_cause_or_none():
    found = [c for s in cc.sentences(PAGE) for c in causes.read(s)]
    assert {(c.cause, c.effect) for c in found} == {("14", "19"), ("17", "19")}
    assert cc.verdict(found, "14") == "a" and cc.verdict(found, "17") == "a"
    assert cc.verdict(found, "04") == "other"
    assert cc.verdict([c for c in found if c.effect != "19"], "14") == "none"


def test_a_page_names_a_fight_by_root_19_s_words():
    assert cc.names_fight(cc.sentences(PAGE))
    assert not cc.names_fight(["The talks resumed in the capital on Monday after a week of meetings."])
