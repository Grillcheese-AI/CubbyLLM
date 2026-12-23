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
