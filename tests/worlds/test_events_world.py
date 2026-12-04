"""Order 0094: the merged history events as a read-only world behind the wiki world. Pinned: a record's facts are its
dates, places and actors under each of its names (never impact or categories); a year before the era reads "BC"; an
end at or before the start is no end; a walk finds an event's date in it through `Stores`; a flagged event's date is
said "around" / "according to tradition", a plain one flat; a world without it answers as before."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.worlds.base import FactStore  # noqa: E402
from cubbyllm.worlds.events_world import EventsWorld, act, facts_of, year_text  # noqa: E402
from cubbyllm.worlds.hdc_store import Stores  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource  # noqa: E402

RECS = [
    {"id": "ev_1", "title": "Founding of Rome", "aliases": ["Foundation of Rome"], "start": -753, "end": None,
     "approx": False, "tradition": True, "region": ["Europe"], "actors": ["Romulus"], "impact": "huge",
     "categories": ["myth"]},
    {"id": "ev_2", "title": "Invention of Cuneiform", "aliases": [], "start": -3500, "end": -3000, "approx": True,
     "tradition": False, "region": ["Middle East"], "actors": ["Sumerians"]},
    {"id": "ev_3", "title": "Battle of Hastings", "aliases": [], "start": 1066, "end": 1066, "approx": False,
     "tradition": False, "region": ["Europe"], "actors": ["William the Conqueror", "Harold Godwinson"]},
    {"id": "ev_4", "title": "Founding of Londinium", "aliases": [], "start": 47, "end": None, "approx": False,
     "tradition": True, "region": ["Europe"], "actors": []},
]


def test_a_records_facts_are_its_dates_places_and_actors_under_each_name():
    fs = facts_of(RECS[0])
    assert "753 BC is the start time of Founding of Rome" in fs and "753 BC is the point in time of Foundation of Rome" in fs
    assert "Romulus is the participant of Foundation of Rome" in fs and "Europe is the location of Founding of Rome" in fs
    assert not any("huge" in f or "myth" in f for f in fs)
    hastings = facts_of(RECS[2])
    assert "1066 is the point in time of Battle of Hastings" in hastings and not any("end time" in f for f in hastings)
    assert "3000 BC is the end time of Invention of Cuneiform" in facts_of(RECS[1])
    assert "753 BC is the inception of Rome" in fs and "3500 BC is the time of discovery or invention of Cuneiform" in facts_of(RECS[1])
    assert act("Death of Julius Caesar") == ("Julius Caesar", "date of death") and act("Battle of Hastings") is None
    assert year_text(-44) == "44 BC" and year_text(1453) == "1453"


class Emitter:
    PLANS = {"What is the inception of Rome?": ("rome", "inception"),
             "What is the time of discovery or invention of cuneiform?": ("cuneiform", "time of discovery or invention"),
             "What is the point in time of the Battle of Hastings?": ("battle of hastings", "point in time"),
             "What is the end time of the Invention of Cuneiform?": ("invention of cuneiform", "end time"),
             "What is the inception of Londinium?": ("londinium", "inception")}

    def emit(self, prompt, max_new_tokens=300, **kw):
        seed, rel = self.PLANS.get(prompt, (None, None))
        if seed is None:
            return "no plan\n"
        return (f'function plan(): str {{\n    bind frame, SEED, "{seed}";\n    bind frame, HOP1, "{rel}";\n'
                '    return recover(frame, SEED);\n}\n')


def loop(with_events=True):
    wiki = FactStore(["paris is the capital of france"], name="wiki")
    world = Stores(wiki, EventsWorld(records=RECS)) if with_events else wiki
    return AskLoop(Emitter(), world=world, source=DictSource({}), lexicon=False, run_fn=exact_vm)


def exact_vm(source, fn):                                # the VM recovering the bound value exactly (a 1-hop's tau is 1)
    got = faithful_vm([])(source, fn)
    return dict(got, similarity=1.0) if got.get("result") is not None else got


def test_a_flagged_date_is_worded_as_the_record_has_it_a_plain_one_flat():
    lp = loop()
    rome = lp.ask("What is the inception of Rome?")
    assert rome["verified"] and rome["answer"] == "753 BC" and rome["reply"] == "According to tradition, 753 BC."
    cun = lp.ask("What is the time of discovery or invention of cuneiform?")
    assert cun["verified"] and cun["reply"] == "Around 3500 BC." and cun["tier"] == "event"
    hast = lp.ask("What is the point in time of the Battle of Hastings?")
    assert hast["verified"] and hast["answer"] == "1066" and hast.get("tier") != "event"
    end = lp.ask("What is the end time of the Invention of Cuneiform?")    # an approx event's end: its own year, said flat
    assert end["verified"] and end["answer"] == "3000 BC"
    lon = lp.ask("What is the inception of Londinium?")                 # a year under 1000 said with its era
    assert lon["verified"] and lon["answer"] == "47" and lon["reply"] == "According to tradition, AD 47."


def test_without_the_world_nothing_is_said_about_the_events():
    rec = loop(with_events=False).ask("What is the inception of Rome?")
    assert not rec["verified"] and rec.get("tier") != "event"
