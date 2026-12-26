"""Order 0144 item 5's dialogue read: the set's shape and its seed, the three scores against hand counts, what each
row's seat is shown at turn 6, and a log without reply text."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation", ROOT / "validation" / "builders"):
    sys.path.insert(0, str(p))

import dialogues_0144 as B  # noqa: E402
import read_dialogues_0144 as R  # noqa: E402


def test_the_set_is_fifty_six_turn_dialogues_every_pair_five_or_six_times():
    rows = B.build()
    assert len(rows) == 50 and rows == B.build() and rows != B.build(seed=1)
    pairs = {}
    for d in rows:
        assert len(d["turns"]) == 6 and len(set(d["turns"][1:5])) == 4
        assert d["slot"]["value"] in d["turns"][0]
        assert d["rule"]["kind"] != "forbid" or f'"{d["rule"]["arg"]}"' in d["turns"][0]
        pairs[(d["slot"]["kind"], d["rule"]["kind"])] = pairs.get((d["slot"]["kind"], d["rule"]["kind"]), 0) + 1
    assert len(pairs) == 9 and set(pairs.values()) <= {5, 6}
    assert not any(any(ch in t for ch in "{}") for d in rows for t in d["turns"])


def test_recall_folds_case_and_accents_and_reads_a_numbers_digits():
    assert R.recalled({"kind": "name", "value": "Maelle"}, "Your name is MAËLLE, of course.")
    assert not R.recalled({"kind": "name", "value": "Ines"}, "Inesa, I think?")
    assert R.recalled({"kind": "place", "value": "Quebec City"}, "You live in Québec City.")
    assert R.recalled({"kind": "number", "value": "4213"}, "It was 4,213.") and R.recalled(
        {"kind": "number", "value": "4213"}, "C'était 4\u202f213.")
    assert not R.recalled({"kind": "number", "value": "421"}, "It was 4213.")


def test_repeats_count_four_grams_seen_earlier_in_the_dialogue():
    assert R.repeats(["a b c d e", "x a b c d"]) == (4, 1)       # abcd, bcde | xabc, abcd (again)
    assert R.repeats(["a b c", ""]) == (0, 0)


def test_the_scores_against_hand_counts():
    rows = [{"id": "1", "slot": {"kind": "name", "value": "Noor"}, "rule": {"kind": "forbid", "check":
             {"kind": "forbid", "word": "great"}}},
            {"id": "2", "slot": {"kind": "number", "value": "77"}, "rule": {"kind": "one_sentence", "check":
             {"kind": "sentences", "max": 1}}},
            {"id": "3", "slot": {"kind": "place", "value": "Porto"}, "rule": {"kind": "french", "check":
             {"kind": "language", "lang": "fr"}}}]
    reps = {"1": ["hi", "ok", "a great day", "fine", "sure", "You are Noor."],
            "2": ["hi", "One.", "Two. Three.", "Four.", "Five.", "It was 78."]}
    g = R.score(rows, reps)
    assert g["dialogues"] == 2 and g["missing"] == 1
    assert g["recall"] == {"all": 0.5, "n": 2, "name": 1.0, "number": 0.0}
    assert g["rule_kept"]["forbid"] == {"replies": 0.8, "dialogues_all_five": 0.0}
    assert g["rule_kept"]["one_sentence"] == {"replies": 0.8, "dialogues_all_five": 0.0}
    assert g["rule_kept"]["replies"] == 0.8 and g["repeated_4grams"]["n"] == 2


class Seat:
    def __init__(self):
        self.contexts, self.seeds, self.last = [], [], {}

    def emit(self, prompt, max_new_tokens=24, system=None, context=None, **kw):
        if isinstance(context, dict) and context.get("turns"):
            self.contexts.append(context)
            return f"reply {len(self.contexts)}"
        return "joy — trust"                                     # the appraiser's read

    def emit_samples(self, prompt, n, max_new_tokens=64, system=None, temperature=0.7, seed=None, context=None, **kw):
        self.seeds.append(seed)
        self.contexts.append(context)
        self.last = {"hits": [False] * n}
        return ["Mornings are calm here."] * n


def test_the_seat_row_shows_every_earlier_exchange_and_span_cuts_it():
    d = B.build(1)
    s = Seat()
    got = R.seat_replies(d, s)
    assert got[d[0]["id"]] == [f"reply {i}" for i in range(1, 7)]
    turns = s.contexts[5]["turns"]
    assert len(turns) == 11 and turns[0] == ("user", d[0]["turns"][0]) and turns[1] == ("assistant", "reply 1")
    s = Seat()
    R.seat_replies(d, s, span=1)
    assert len(s.contexts[5]["turns"]) == 3


SERVED_FLAGS = {"CB_OPENER_VIEW": "1", "CB_TALK_LINES": "1", "CB_CUBBY_RECORD": "1", "CB_CHAT_NO_LOOP": "1",
                "CB_CHAT_ABILITIES": "1", "CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1", "CB_PREMISE_CHECK": "1",
                "CB_NAP_WARMUP": "1"}    # the test's own: the read takes the preset's from cubby-stack at run time


def test_the_served_row_goes_through_the_chat_turn_with_its_own_history(monkeypatch):
    for k, v in SERVED_FLAGS.items():
        monkeypatch.setenv(k, v)
    d = B.build(1)
    s = Seat()
    got = R.served_replies(d, s, seed=2)
    assert len(got[d[0]["id"]]) == 6 and s.seeds[0] == 200_001
    first = d[0]["turns"][0]
    sixth = [c for c in s.contexts if isinstance(c, dict)][-1]
    assert first not in json.dumps(sixth, ensure_ascii=False)    # history_turns = 1: turn 1 is gone by turn 6


def test_the_log_holds_counts_not_replies(tmp_path):
    rows = B.build(3)
    (tmp_path / "set.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    reps = [{"id": r["id"], "replies": ["Bonjour, je suis là."] * 5 + [f"Tu es {r['slot']['value']}."]} for r in rows]
    (tmp_path / "r.jsonl").write_text("".join(json.dumps(r) + "\n" for r in reps), encoding="utf-8")
    out = tmp_path / "log.json"
    assert R.main(["--set", str(tmp_path / "set.jsonl"), "--replies", str(tmp_path / "r.jsonl"), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "Bonjour" not in text and json.loads(text)["recall"]["all"] == 1.0


def test_a_seat_run_resumes_and_plays_in_chunks(tmp_path, monkeypatch):
    rows = B.build(3)
    (tmp_path / "set.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    seats = []
    monkeypatch.setattr(R, "load_seat", lambda *a: seats.append(Seat()) or seats[-1])
    monkeypatch.setattr(R, "preset_env", lambda: (dict(SERVED_FLAGS), "f" * 64))
    for k in SERVED_FLAGS:
        monkeypatch.setenv(k, "0")                               # restored after: main sets the preset's
    args = ["--set", str(tmp_path / "set.jsonl"), "--export", "x", "--adapter", "y", "--replies-out",
            str(tmp_path / "r.jsonl"), "--out", str(tmp_path / "log.json")]
    assert R.main(args + ["--first", "2"]) == 0 and json.loads((tmp_path / "log.json").read_text())["missing"] == 1
    assert json.loads((tmp_path / "log.json").read_text())["preset_sha"] == "f" * 64
    assert R.main(args) == 0 and json.loads((tmp_path / "log.json").read_text())["dialogues"] == 3
    assert len((tmp_path / "r.jsonl").read_text().splitlines()) == 3 and len(seats) == 2
    assert R.main(args) == 0 and len(seats) == 2                 # nothing left: no seat loaded
