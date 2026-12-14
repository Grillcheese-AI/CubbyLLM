"""H-E15 pins: the emitter never copies a name or a number. The host extracts the spans, annotates the question,
checks the program (unknown slot, copied literal, unused spans) and fills it; the training harvest converts to
the slot form without a name index. No model, no VM."""
from __future__ import annotations

import pytest

from cubbyllm.reasoning.slots import NameIndex, SlotEmitter, SlotRefused, SpanIndex, extract, to_slots

NAMES = ["Siege of Vienna", "Vienna", "Treaty of Karlowitz", "Iridomyrmex bigi", "Ottoman Empire"]


def test_extract_takes_the_longest_match_left_to_right_and_numbers_by_position():
    idx = SpanIndex(NAMES)
    t = extract("What led to the Siege of Vienna in 1683, and how did the Ottoman Empire respond?", idx)
    assert [(s.id, s.text) for s in t.spans] == [("$E1", "Siege of Vienna"), ("$E2", "Ottoman Empire"), ("$N1", "1683")]
    assert t.annotate() == "What led to the [E1: Siege of Vienna] in [N1: 1683], and how did the [E2: Ottoman Empire] respond?"
    t2 = extract("Vienna, then the siege of vienna", idx)
    assert [s.text for s in t2.spans] == ["Vienna", "siege of vienna"], "case-insensitive, and 'Vienna' alone when the longer name is not there"


def test_referents_come_from_the_context_graph_and_are_not_in_the_text():
    t = extract("and what came of it?", SpanIndex(NAMES), referents={"it": "Siege of Vienna"})
    assert [(s.id, s.text, s.kind) for s in t.spans] == [("$R1", "Siege of Vienna", "R")]
    assert t.annotate() == "and what came of it?  [R1 = Siege of Vienna]"
    assert t.fill('bind frame, SEED, "$R1";') == 'bind frame, SEED, "Siege of Vienna";'


PROGRAM = '''use vsa;
program CotPlan implements ISolve {
    public function solve(mention: str): str {
        create frame: number;
        bind frame, SEED, "%s";
        bind frame, HOP1, "parent taxon";
        return recover(frame, SEED);
    }
}'''


def test_check_refuses_an_unknown_slot_and_a_copied_name_and_reports_unused_spans():
    idx = SpanIndex(NAMES)
    t = extract("What is the parent taxon of Iridomyrmex bigi, unlike Vienna?", idx)
    ok = t.check(PROGRAM % "$E1")
    assert ok.ok and ok.referenced == ["$E1"] and ok.unused_entities == ["$E2"] and ok.copied == []
    unknown = t.check(PROGRAM % "$E7")
    assert not unknown.ok and "unknown slot $E7" in unknown.reason
    copied = t.check(PROGRAM % "Iridomyrmex bigi")
    assert not copied.ok and "copied instead of a slot" in copied.reason and copied.copied == ["Iridomyrmex bigi"]
    relation_literal = t.check(PROGRAM % "$E1")          # "parent taxon" is a relation, not a span: allowed
    assert relation_literal.ok
    assert t.fill(PROGRAM % "$E1") == PROGRAM % "Iridomyrmex bigi"


def test_numbers_are_slots_too_and_a_copied_number_is_refused():
    t = extract("Natalia sold 48 clips in April and half as many in May. How many in all?")
    assert [(s.id, s.text) for s in t.spans] == [("$N1", "48"), ("$N2", "half")]
    good = "create s0 : quantity;\n assign s0 = $N1;\n div s0, $N2;\n create s1 : quantity;\n assign s1 = $N1;\n add s1, s0;"
    assert t.check(good).ok
    assert t.fill(good).count("48") == 2 and "div s0, 2;" in t.fill(good) and "$N" not in t.fill(good)
    bad = good.replace("$N1", "48", 1)
    v = t.check(bad)
    assert not v.ok and v.copied == ["48"]
    assert not t.check("assign s0 = 2;").ok, "since 2026-09-30 'half' is the question's 2: the host places it"
    digits = extract("Natalia sold 48 clips in April and half as many in May.", words=False)
    assert digits.check("div s0, 2;").ok, "digits only (the 2026-09-29 slot files): half = 2 was the model's to write"


def test_the_harvest_converts_without_a_name_index():
    prompt = "What is the component of the instance of the parent taxon of iridomyrmex bigi?"
    ann, prog, table, stats = to_slots(prompt, PROGRAM % "iridomyrmex bigi")
    assert ann == "What is the component of the instance of the parent taxon of [E1: iridomyrmex bigi]?"
    assert 'bind frame, SEED, "$E1";' in prog and 'bind frame, HOP1, "parent taxon";' in prog
    assert stats == {"entities_slotted": 1, "entities_kept": 0, "numbers_slotted": 0, "spans": 1}
    assert table.fill(prog) == PROGRAM % "iridomyrmex bigi", "fill is the exact inverse on the harvest"
    # a literal the prompt does not carry stays as it is, and is counted
    ann2, prog2, _, stats2 = to_slots("Who wrote it?", PROGRAM % "Hamlet")
    assert 'bind frame, SEED, "Hamlet";' in prog2 and stats2["entities_kept"] == 1 and ann2 == "Who wrote it?"
    arith = "Natalia sold 48 clips and then 24 more."
    _, p3, _, s3 = to_slots(arith, "assign s0 = 48;\n add s0, 24;\n div s0, 2;")
    assert p3 == "assign s0 = $N1;\n add s0, $N2;\n div s0, 2;" and s3["numbers_slotted"] == 2


class FakeInner:
    def __init__(self, reply):
        self.reply, self.seen = reply, []

    def emit(self, prompt, max_new_tokens=768, **kw):
        self.seen.append(prompt)
        return self.reply


def test_slot_emitter_annotates_checks_and_fills_and_refuses_a_copy():
    idx = SpanIndex(NAMES)
    inner = FakeInner(PROGRAM % "$E1")
    e = SlotEmitter(inner, idx)
    out = e.emit("What is the parent taxon of Iridomyrmex bigi?")
    assert inner.seen == ["What is the parent taxon of [E1: Iridomyrmex bigi]?"]
    assert out == PROGRAM % "Iridomyrmex bigi" and e.last["verdict"].ok
    copier = SlotEmitter(FakeInner(PROGRAM % "Iridomyrmex bigi"), idx)
    with pytest.raises(SlotRefused) as ex:
        copier.emit("What is the parent taxon of Iridomyrmex bigi?")
    assert "copied" in str(ex.value) and not copier.last["verdict"].ok
    wrong = SlotEmitter(FakeInner(PROGRAM % "$E2"), idx)
    with pytest.raises(SlotRefused):
        wrong.emit("What is the parent taxon of Iridomyrmex bigi?")      # only $E1 exists: unknown slot


class FakeSampler(FakeInner):
    def __init__(self, replies):
        super().__init__(None)
        self.replies = replies

    def emit_samples(self, prompt, n, max_new_tokens=96, **kw):
        self.seen.append((prompt, n))
        return self.replies[:n]


def test_slot_emitter_samples_are_annotated_checked_and_filled_and_a_copy_is_left_out():
    """Order 0132: practice's sampled plans go through the slots as one emit does (the served programs seat is a
    `SlotEmitter` around the 450M's emitter); a seat that cannot sample gives none."""
    idx = SpanIndex(NAMES)
    inner = FakeSampler([PROGRAM % "$E1", PROGRAM % "Iridomyrmex bigi", PROGRAM % "$E2", PROGRAM % "$E1"])
    got = SlotEmitter(inner, idx).emit_samples("What is the parent taxon of Iridomyrmex bigi?", 4)
    assert inner.seen == [("What is the parent taxon of [E1: Iridomyrmex bigi]?", 4)]
    assert got == [PROGRAM % "Iridomyrmex bigi"] * 2                    # the copy and the unknown slot are left out
    assert SlotEmitter(FakeInner(PROGRAM % "$E1"), idx).emit_samples("Iridomyrmex bigi?", 3) == []


# -- numbers the question writes in words, and numbers matched by value (2026-09-30) -------------------------

def test_number_words_are_slots_that_fill_with_their_value():
    t = extract("Four friends buy twice as many as the 12 pens, plus twenty-five more and a dozen caps.")
    got = [(s.id, s.text, s.filled) for s in t.spans]
    assert got == [("$N1", "Four", "4"), ("$N2", "twice", "2"), ("$N3", "12", "12"), ("$N4", "twenty-five", "25"),
                   ("$N3", "dozen", "12")], "one id per value: 'a dozen' is the 12 already slotted"
    assert t.annotate().startswith("[N1: Four] friends buy [N2: twice] as many")
    assert t.fill("assign s0 = $N1; mul s0, $N2; add s0, $N4;") == "assign s0 = 4; mul s0, 2; add s0, 25;"
    assert [s.text for s in extract("someone bought ten-ish apples", words=True).spans] == [], "only whole words"
    assert extract("Four friends", words=False).spans == []


def test_a_number_is_matched_by_value_not_by_spelling():
    t = extract("A croissant costs $3.50 and four more cost 1,200 cents.")
    assert t.check("assign s0 = 3.5;").copied == ["3.5"], "3.5 is the $3.50 the host had"
    assert t.check("assign s0 = 4;").copied == ["4"], "4 is 'four', written out instead of its slot"
    assert t.check("assign s0 = 1200;").copied == ["1200"]
    assert t.check("assign s0 = $N1; mul s0, 60;").ok, "a unit constant no slot holds is the emitter's to write"
    _, slotted, _, st = to_slots("A croissant costs $3.50 on Saturdays.", "assign s0 = 3.5; mul s0, 52;")
    assert slotted == "assign s0 = $N1; mul s0, 52;" and st["numbers_slotted"] == 1


def test_a_name_index_adds_the_questions_own_capitalised_runs_for_names_the_host_lacks():
    """2026-10-17, serving the 450M: an entity the store has not fetched yet had no slot, and a program naming
    a missing slot was refused before the loop could fetch anything. The question's capitalised runs fill in,
    frame words trimmed; the store's own names still win, and a lowercase unknown name stays unslotted."""
    idx = NameIndex(NAMES)
    t = extract("Who is the mother of Justin Trudeau?", idx)
    assert [(s.id, s.text) for s in t.spans] == [("$E1", "Justin Trudeau")]
    assert t.annotate() == "Who is the mother of [E1: Justin Trudeau]?"
    t = extract("What is the capital of the country of citizenship of Justin Trudeau?", idx)
    assert [s.text for s in t.spans if s.kind == "E"] == ["Justin Trudeau"]
    t = extract("Where was Marie Curie born?", idx)
    assert [s.text for s in t.spans if s.kind == "E"] == ["Marie Curie"]
    t = extract("When did the Siege of Vienna end, and who signed the Treaty of Karlowitz?", idx)
    assert [s.text for s in t.spans if s.kind == "E"] == ["Siege of Vienna", "Treaty of Karlowitz"]   # the index's, as before
    t = extract("Is Oak Park in the United States of America?", idx)
    assert [s.text for s in t.spans if s.kind == "E"] == ["Oak Park", "United States of America"]
    assert [s.text for s in extract("who is the prime minister of canada?", idx).spans if s.kind == "E"] == []
    assert [s.text for s in extract("Explain photosynthesis.", idx).spans if s.kind == "E"] == []   # a lone initial capital
    assert [s.text for s in extract("Who was Pierre?", idx).spans if s.kind == "E"] == ["Pierre"]
    assert [s.text for s in extract("Name the Ottoman Empire's capital.", idx).spans if s.kind == "E"] == ["Ottoman Empire's"] or \
           [s.text for s in extract("Name the Ottoman Empire's capital.", idx).spans if s.kind == "E"] == ["Ottoman Empire"]

