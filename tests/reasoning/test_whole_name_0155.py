"""Order 0155 item 2e: under CB_PLACE_SUBJECT=1, hop 0 never serves a split of the tail that cuts inside a name placed
whole. The row's shape (0152's spent set): the placed name holds " of ", and a fact about its last part was learned on
an earlier turn. Off, or with no such name placed, the splits are as before."""
from cubbyllm.reasoning import place_subject
from cubbyllm.reasoning.index import TripleIndex
from cubbyllm.reasoning.planner import QuestionPlan, Triple, accepts, tail_splits

LEARNED = "Hibatullah Akhundzada is the head of state of Afghanistan"       # learned on today's Afghanistan, earlier
OTHER = "Yamandú Orsi is the head of state of Uruguay"                        # the relation is reused (>= 2 facts)
PLAN = QuestionPlan(relations=[None], tail="head of state of republic of afghanistan", n_hop=1)
FACT = Triple(subj="Afghanistan", rel="head of state", obj="Hibatullah Akhundzada")


def placed(monkeypatch, names, flag="1"):
    monkeypatch.setenv("CB_PLACE_SUBJECT", flag)
    monkeypatch.setattr(place_subject, "LAST", {"question": "Who is the head of state of Republic of Afghanistan?",
                                                "placed": names})


def test_a_part_of_a_placed_name_never_serves_hop_0(monkeypatch):
    placed(monkeypatch, ["Republic of Afghanistan"])
    assert ("head of state of republic", "afghanistan") not in tail_splits(PLAN.tail)
    assert ("head of state", "republic of afghanistan") in tail_splits(PLAN.tail)
    assert TripleIndex([LEARNED, OTHER]).hop(PLAN, 0, None) == []
    assert not accepts(PLAN, 0, None, FACT)                                  # the search tier reads the same splits


def test_off_or_nothing_placed_the_splits_are_as_before(monkeypatch):
    for names, flag in ((["Republic of Afghanistan"], "0"), ([], "1"), (["Afghanistan"], "1")):
        placed(monkeypatch, names, flag)
        assert ("head of state of republic", "afghanistan") in tail_splits(PLAN.tail)
        assert [f for f, _t in TripleIndex([LEARNED, OTHER]).hop(PLAN, 0, None)] == [LEARNED]


def test_a_name_the_tail_does_not_end_with_cuts_nothing(monkeypatch):
    placed(monkeypatch, ["Kingdom of Norway"])
    assert ("head of state of republic", "afghanistan") in tail_splits(PLAN.tail)


def test_an_article_inside_the_name_is_read_as_the_split_reads_it(monkeypatch):
    placed(monkeypatch, ["Democratic Republic of the Congo"])
    splits = tail_splits("capital of democratic republic of the congo")
    assert splits == [("capital", "democratic republic of the congo")]      # "congo" (article dropped) is a cut
