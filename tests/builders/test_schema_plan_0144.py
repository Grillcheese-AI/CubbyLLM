"""Order 0144's schema-planning bench (Cowork 18:15, 18:21): truth from the generator, the hold-out by whole families."""
import csv
import io
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation" / "builders"))
import schema_plan_0144 as G  # noqa: E402
import schema_plan_vocab_0144 as V  # noqa: E402


def _mount(tmp_path, schema):
    from cubbyllm.worlds.firm import nightly
    from cubbyllm.worlds.firm.index import FirmIndex
    from cubbyllm.worlds.firm.typed import TypedFirm
    root = tmp_path / "Firm"
    for t in schema["tables"]:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow([h["name"] for h in t["headers"]])
        w.writerows(t["rows"])
        (root / t["file"]).parent.mkdir(parents=True, exist_ok=True)
        (root / t["file"]).write_text(buf.getvalue(), encoding="utf-8")
    nightly.run(root, tmp_path / "s.sqlite", lambda *_: None)
    return TypedFirm(FirmIndex(tmp_path / "s.sqlite"))


@pytest.mark.parametrize("split", ["dev", "test"])
def test_the_answer_is_at_its_place_when_the_firm_is_mounted(tmp_path, split):
    samples = [s for s in G.generate(split, 60, 11) if s["plan"]][:12]
    assert samples
    for n, s in enumerate(samples):
        t = _mount(tmp_path / str(n), s["schema"])
        at = [c for r in t.rows for c in r["cells"] if c["place"] == s["place"]]
        assert len(at) == 1 and at[0]["value"] == s["answer"], (s["id"], s["place"])
        row = next(r for r in t.rows if any(c["place"] == s["place"] for c in r["cells"]))
        assert row["key"] == s["plan"]["subject"] and at[0]["header"] == s["plan"]["relation"]


def test_dev_and_test_share_no_family_trade_or_header_wording():
    dev, test = G.generate("dev", 400, 1), G.generate("test", 200, 2)
    assert {s["family"] for s in dev} <= set(G.FAMILIES["dev"]) and {s["family"] for s in test} <= set(G.FAMILIES["test"])
    assert not {s["trade"] for s in dev} & {s["trade"] for s in test}
    keys = {k for _stems, ks, _p, _c in V.TABLES.values() for k in ks}

    def wordings(samples):
        return {h["name"] for s in samples for t in s["schema"]["tables"] for h in t["headers"]} - keys
    concept_words = {w for c in V.CONCEPTS.values() for w in c[1] + c[2]}
    assert not (wordings(dev) & wordings(test) & concept_words)


def test_a_test_familys_refusals_use_its_own_frames():
    """Every test-side question, refusal or not, is in a test family's frames, never a dev family's."""
    import re

    def rx(f):
        return re.compile(re.sub(r"\\\{[a-z]\\\}", ".+", re.escape(G.fold(f))) + "$")
    test_rx = [rx(f) for fam in G.FAMILIES["test"] for side in G.T[fam] for f in side]
    test_rx += [rx(f) for side in G.WHEN["test"] for f in side]
    for s in G.generate("test", 300, 3):
        assert any(r.match(G.fold(s["question"])) for r in test_rx), s["question"]


def test_a_crossing_refuses():
    with pytest.raises(ValueError):
        G.generate("dev", 1, 0, family="Q3")
    with pytest.raises(ValueError):
        G.generate("test", 1, 0, trade="bakery")


def test_a_refusal_has_no_plan_and_a_reason():
    for s in G.generate("dev", 200, 5):
        assert (s["plan"] is None) == (s["refusal"] is not None) and (s["refusal"] is None or s["refusal"] in G.REFUSALS)
        if s["refusal"] == "no_thing":
            assert all(s["question"].lower().find(r[0].lower()) < 0 for t in s["schema"]["tables"] for r in t["rows"])


def _held_out_headers():
    """Every header of the held-out firms' tables (Cedar Row, Paysages Laforêt), never printed."""
    out = set()
    for firm in ("firm_0148", "firm_0148_fr"):
        src = ROOT / "validation" / firm / "source" / "tables.json"
        if not src.exists():
            continue
        for sheets in json.loads(src.read_text(encoding="utf-8")).values():
            tables = sheets.values() if isinstance(sheets, dict) else [sheets]
            for rows in tables:
                if rows and isinstance(rows[0], list):
                    out |= {G.strip_accents(str(h)).lower().strip() for h in rows[0]}
    return out


def test_no_held_out_header_is_in_the_word_lists_but_the_generic_ones():
    held = _held_out_headers()
    if not held:
        pytest.skip("no held-out firm on this machine")
    ours = {G.strip_accents(w).lower().strip() for c in V.CONCEPTS.values() for w in c[1] + c[2]}
    ours |= {G.strip_accents(k).lower() for _s, ks, _p, _c in V.TABLES.values() for k in ks}
    leak = (held & ours) - V.GENERIC
    assert not leak, f"{len(leak)} held-out header(s) in the generator's lists"


def test_a_join_asks_for_the_name():
    """Dev read, 2026-12-23: "Which company is the Client no. for F-603?" asked the id column and wanted the join."""
    for s in [s for s in G.generate("dev", 300, 9, family="Q5") if s["plan"]]:
        q = G.fold(s["question"])
        assert ("name" in q or "nom" in q or "raison sociale" in q) and "which company is the" not in q, s["question"]


def test_a_header_word_holds_its_other_language_wording():
    """Dev read: "statut" asked over "Status" and "State" names one of them, so it can't ask two attributes."""
    assert {"status", "statut"} <= V.header_words("Status")
    assert {"state", "etat"} <= V.header_words("State")
    assert "statut" not in V.header_words("State")


def test_two_things_records_the_values_that_fit():
    for s in G.generate("dev", 600, 4):
        if s["refusal"] == "two_things":
            assert s["fitting"] and len(set(s["fitting"])) > 1


def test_the_bench_scores_a_value_against_the_generators_place():
    sys.path.insert(0, str(ROOT / "validation"))
    import bench_schema_plan_0144 as B
    s = {"plan": {"subject": "O-1"}, "answer": "42", "place": {"file": "a.csv", "cell": "C2"}}
    assert B.score(s, {"kind": "answer", "value": "42", "places": [{"file": "a.csv", "cell": "C2"}]}) == "right"
    assert B.score(s, {"kind": "answer", "value": "41", "places": [{"file": "a.csv", "cell": "C2"}]}) == "wrong"
    assert B.score(s, {"kind": "dont_know"}) == "refused"
    assert B.score({"plan": None}, {"kind": "answer", "value": "1", "places": []}) == "wrong"
    assert B.score({"plan": None}, {"kind": "dont_know"}) == "refused_right"


def test_the_seats_answer_binds_only_a_cell_the_firm_has(tmp_path):
    sys.path.insert(0, str(ROOT / "validation"))
    import bench_schema_plan_0144 as B
    s = next(s for s in G.generate("dev", 60, 11) if s["plan"] and not s["plan"]["hops"])
    _idx, typed = B.mount(s["schema"], tmp_path)
    p = s["plan"]
    b = B.seat_bind(typed, s["question"], f"{p['file']} | {p['subject']} | {p['relation']}")
    assert b["bound"] and b["cell"]["value"] == s["answer"]
    assert not B.seat_bind(typed, s["question"], "refuse | key | column.")["bound"]
    assert not B.seat_bind(typed, s["question"], f"{p['file']} | X-0000 | {p['relation']}")["bound"]
