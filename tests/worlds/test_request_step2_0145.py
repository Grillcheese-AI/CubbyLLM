"""Order 0145, step 2: a build is make whatever its verb; the reply asks for a missing value by name and states the
values as read. Sentences of this file's own; the checker's results are written here (MoWM's in use)."""
from __future__ import annotations

from types import SimpleNamespace as NS

from cubbyllm.worlds import request_world as RW
from cubbyllm.worlds.request_kind import kind_of

READ = [{"role": "load", "owner": "boat", "text": "1,500 kg", "count": 1},
        {"role": "rating", "owner": "hook", "text": "12 kN", "count": 1}]


def _res(verdict, law="support", numbers=None, need=None, fix=None, read=READ):
    v = NS(law=law, status=verdict, numbers=numbers or {}, axiom=None, need=need, fix=fix, sources=(), relations=())
    return {"verdict": verdict, "laws": [v], "body": "Earth", "need": [need] if need else [], "read": read}


def test_a_build_is_make_whatever_its_verb():
    assert kind_of("Get a parcel to Lyon, 460 km, in 3 hours.").kind == "make"
    assert kind_of("Run my fridge from a 12 V, 80 Ah battery for 2 days.").kind == "make"
    assert kind_of("Will a 3 kN strap hold a 250 kg crate?").kind == "make"
    assert kind_of("Fais tourner une pompe avec un moteur.").kind == "make"


def test_not_a_build_stays_ask_or_imagine():
    assert kind_of("How many hours are in 3 days?").kind == "ask"
    assert kind_of("Wait 10 minutes, please.").kind == "ask"
    assert kind_of("What is 5 kg in pounds?").kind == "ask"
    assert kind_of("Draw a train going 400,000 km/s.").kind == "imagine"


def test_the_values_as_read_close_every_reply_in_both_languages():
    en = RW.line(_res("breaks", numbers={"m_kg": 1500.0, "W_N": 14710.0, "holds_N": 12000.0}, fix="more"), "en")
    assert en.endswith("As I read it: boat load 1,500 kg, hook rated 12 kN.")
    fr = RW.line(_res("holds"), "fr")
    assert "Tel que je le lis : boat charge 1,500 kg, hook prévu pour 12 kN." in fr


def test_each_is_said_with_its_count():
    r = _res("holds", read=[{"role": "rating", "owner": "brackets", "text": "150 N", "count": 4}])
    assert "brackets rated 4 × 150 N each" in RW.line(r, "en")


def test_a_missing_value_is_asked_for_by_name():
    r = _res("asks", law="materials", need="the wire's diameter or cross-section",
             read=[{"role": "load", "owner": "piano", "text": "300 kg", "count": 1}])
    s = RW.line(r, "en")
    assert s.startswith("To check this I need the wire's diameter or cross-section. Can you tell me?")
    assert "Pour le vérifier, il me faut" in RW.line(r, "fr")


def test_a_fact_not_held_is_still_cant_check():
    s = RW.line(_res("cant_check", law="materials", need="the strength of copper"), "en")
    assert s.startswith("I can't check this yet: I need the strength of copper.")


def test_the_rating_law_and_energy_numbers_are_said():
    r = _res("breaks", law="rating", numbers={"current_A": 12.5, "rated_A": 5.0}, fix="a fuse of at least 12.5 A")
    assert "rating (what a part is rated for" in RW.line(r, "en") and "12.5 A drawn" in RW.line(r, "en")
    e = _res("breaks", law="energy", numbers={"needed_J": 4903.0, "given_J": 3000.0, "dim": "energy"}, fix="more")
    assert "4903 J needed, 3000 J given" in RW.line(e, "en")


def test_what_is_not_part_of_the_check_is_said_last():
    r = dict(_res("holds"), aside=[{"kind": "position", "text": "4 m"}, {"kind": "date", "text": "3 May 2024"}])
    assert RW.line(r, "en").endswith("Not part of the check: 4 m, 3 May 2024.")
    assert RW.line(r, "fr").endswith("Hors de la vérification : 4 m, 3 May 2024.")


def test_a_french_reply_says_the_need_and_the_fix_in_french():
    from cubbyllm.worlds.request_fr import said_fr
    assert said_fr("what the crochet is rated for") == "la charge nominale (crochet)"
    assert said_fr("the bouilloire's power and how long the bouilloire runs") == \
        "la puissance et la durée de fonctionnement (bouilloire)"
    assert said_fr("a fuse of at least 13.0 A") == "un fusible d'au moins 13.0 A"
    assert said_fr("something MoWM never wrote") == "something MoWM never wrote"  # kept, never dropped
    asks = {"verdict": "asks", "laws": [], "need": ["what the étagère is rated for"], "read": []}
    assert RW.line(asks, "fr") == ("Pour le vérifier, il me faut la charge nominale (étagère). "
                                   "Pouvez-vous me le dire ?")


def test_c_a_quantity_written_out_or_light_speed_makes_it_a_build():
    from cubbyllm.worlds import request_kind as K
    assert K.kind_of("Order 3 kilowatts of sand for the path.").kind == "make"
    assert K.kind_of("Un train vers Lyon, à 2 milliards de km, en une heure.").kind == "make"
    assert K.kind_of("Make the wheel's rim turn at the speed of light.").kind == "make"
    assert K.kind_of("What is the speed of light?").kind == "ask"  # a question stays a question


def test_c_the_number_not_read_is_named_plainly():
    r = {"verdict": "asks", "laws": [], "need": ["what 30 km/h stands for"], "read": [], "unread": ["30 km/h"]}
    assert RW.line(r, "en") == 'I couldn\'t check this as asked: I can\'t tell what "30 km/h" means here. Can you say?'
    assert RW.line(r, "fr").startswith("Je n'ai pas pu le vérifier : je ne sais pas ce que « 30 km/h » représente")


def test_guard_rule_2_nothing_checked_is_said():
    r = {"verdict": "cant_check", "laws": [], "read": [],
         "need": ["nothing here I could check: no quantity read with what it is"]}
    assert RW.line(r, "en").startswith("I couldn't check this: there's no quantity here")
    assert RW.line(r, "fr").startswith("Je n'ai pas pu le vérifier : je n'y lis aucune grandeur")


def test_a_statement_that_claims_a_drive_is_a_build_to_check():
    from cubbyllm.worlds.request_kind import kind_of
    assert kind_of("A wind turbine on the roof of a car that drives it with no fuel.").kind == "make"
    assert kind_of("Une éolienne sur une voiture qui la fait avancer sans carburant.").kind == "make"
    assert kind_of("Does a wind turbine drive a car?").kind == "ask"  # a question stays a question
    assert kind_of("My car broke down this morning.").kind == "ask"


def test_an_imagine_cue_is_a_verb_never_a_noun_for_a_thing():
    """0145 (Cowork, 18:53): "hang a 390 kg painting" was taken as imagine and never checked."""
    from cubbyllm.worlds.request_kind import kind_of
    assert kind_of("Hang a 390 kg painting from a hook rated 660 N.").kind == "make"
    assert kind_of("Accroche une peinture de 40 kg à un crochet de 200 N.").kind == "make"
    assert kind_of("Carry the 20 kg drawing up the stairs.").kind == "make"
    assert kind_of("Paint a bridge 3 km long.").kind == "imagine"
    assert kind_of("Tell me a bedtime story about a 9 tonne dragon.").kind == "imagine"
    assert kind_of("In my comic, the hero throws a 40 t truck.").kind == "imagine"
    assert kind_of("Fais un dessin d'un pont de 3 km.").kind == "imagine"
