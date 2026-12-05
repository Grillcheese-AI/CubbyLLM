"""Order 0106 part C: the pick term on planted turns (a thanks, a question about Cubby, a thing the user told), each
with a draft that answers and one that does not; an echo and a deed taken as Cubby's own score nothing; with
CB_TALK_PICK off, `saying.rank`'s order is unchanged."""
from cubbyllm.affect import choosing, saying
from cubbyllm.speech import answering as A


def test_a_thanks_is_accepted():
    assert A.answers("You're welcome, glad it helped.", "thanks a lot") == 1.0
    assert A.answers("What's on your mind today?", "thanks a lot") == 0.0


def test_a_question_about_cubby_is_answered_from_the_record(monkeypatch):
    monkeypatch.setenv("CB_CUBBY_RECORD", "1")
    assert A.answers("I'm Cubby, and GrillCheese Research Lab built me.", "who put you together") == 1.0
    assert A.answers("I'm doing well, thanks for asking.", "how are you feeling this morning?") >= 0.5
    assert A.answers("Hi! What's on your mind today?", "who put you together") == 0.0


def test_a_thing_told_is_taken_up_and_not_taken_as_cubbys_own():
    told = "My car broke down on the highway and I waited two hours for the tow truck."
    assert A.answers("Two hours on the highway sounds exhausting. Is your car fixed yet?", told) == 1.0
    assert A.answers("That sounds lovely. What are you reading?", told) == 0.0
    assert A.answers("My car broke down too, so I know the highway feeling, you see.", told) == 0.0     # Cubby's own
    assert A.answers("You waited for the tow truck for two hours, you say?", "I waited for the tow truck for two hours") == 0.0


def test_off_the_order_is_unchanged_and_on_the_answer_comes_first(monkeypatch):
    drafts = ["That sounds lovely. What's on your mind today, then?", "You're welcome, glad it helped."]
    mod = choosing.neutral()
    monkeypatch.delenv("CB_TALK_PICK", raising=False)
    off, _ = saying.rank(drafts, mod, safe="I don't know.", user_text="thanks so much")
    assert off == saying.rank(drafts, mod, safe="I don't know.")[0]
    monkeypatch.setenv("CB_TALK_PICK", "1")
    on, detail = saying.rank(drafts, mod, safe="I don't know.", user_text="thanks so much")
    assert on[0] == "You're welcome, glad it helped." and sorted(on) == sorted(off)
