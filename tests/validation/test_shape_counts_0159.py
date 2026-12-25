"""The shape counts after 0159 (offline): the loop's own time check on a made fact, the shapes read from a subject."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import shape_counts_0159 as S  # noqa: E402


def test_the_shapes_of_a_subject():
    assert S.shape_of("Richard Reading, CdeG(B)", "P19") == "a bracket with no space"
    assert S.shape_of("Tommy Sale (rugby league)", "P19") is None
    assert S.shape_of("Alexandre Dumas fils", "P19") == "a lower-case end"
    assert S.shape_of("Sammy Davis jr.", "P20") == "a lower-case end"
    assert S.shape_of("Frans van Mieris l'Ancien", "P19") == "an elided end (l'Ancien)"
    assert S.shape_of("Han dynasty", "P36") is None                     # not a person's question
    assert S.shape_of("Victor Hugo", "P19") is None


def test_the_time_check_on_a_made_fact_flags_off():
    from cubbyllm.reasoning.everyday import EverydayForms
    with S.flags({}):
        ev = EverydayForms()
        assert S.refused_by_check("Where was Victor Hugo born?", "place of birth", ev) is None
        assert S.refused_by_check("What is the place of birth of Victor Hugo?", "place of birth", ev) is None
        assert S.refused_by_check("What is the birthplace of Victor Hugo?", "place of birth", ev) == \
            "asked in the present, the event carries no date"
        assert S.refused_by_check("When is Victor Hugo's birthday?", "date of birth", ev) == \
            "asked in the present, it happened in 1802"
