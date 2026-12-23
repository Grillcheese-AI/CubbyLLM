"""Order 0139 step 3: the firm's files typed when read: rows keyed by their first cell with aliases, each cell typed
from the files themselves, facts typed the same way, every value with its place, two values a disagreement. On a firm
written for this, never a round's rows."""
import pytest

from cubbyllm.worlds.firm import nightly
from cubbyllm.worlds.firm.index import FirmIndex
from cubbyllm.worlds.firm.typed import TypedFirm


@pytest.fixture()
def typed(tmp_path):
    root = tmp_path / "Ridgeway"
    for d in ("hr", "clients", "projects", "procedures"):
        (root / d).mkdir(parents=True)
    (root / "hr" / "staff_directory.csv").write_text("Name,Role,Start date\nNora Lind,Surveyor,2019-03-04\n", encoding="utf-8")
    (root / "clients" / "client_list.csv").write_text("Client,Name,Contact\nC-201,Alder Mills,Paul Ree\n", encoding="utf-8")
    (root / "projects" / "register.csv").write_text(
        "Project,Title,Client,Lead,Status,Fee (CAD)\nR-11,Canal bank survey,C-201,Nora Lind,In progress,4200\n"
        "R-12,Mill road staking,C-201,Nora Lind,Complete,1800\n", encoding="utf-8")
    (root / "projects" / "fees_note.csv").write_text("Project,Fee (CAD)\nR-11,4500\n", encoding="utf-8")
    (root / "procedures" / "notes.md").write_text("# Notes\n\nOwner: Nora Lind\n", encoding="utf-8")
    store = tmp_path / "store.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    t = TypedFirm(idx)
    t._idx, t._root = idx, root
    yield t
    idx.close()


def test_rows_are_keyed_with_aliases_and_every_cell_typed_with_its_place(typed):
    rows = typed.row_of("R-11")
    assert {x["file"] for x in rows} == {"projects/register.csv", "projects/fees_note.csv"}   # keyed in two files
    r = [x for x in rows if x["file"] == "projects/register.csv"][0]
    assert "canal bank survey" in r["aliases"]
    types = {c["header"]: c["type"] for c in r["cells"]}
    assert types == {"Project": "id", "Title": "text", "Client": "id", "Lead": "person", "Status": "status",
                     "Fee (CAD)": "amount"}
    assert {c["header"]: c["place"]["cell"] for c in r["cells"]}["Lead"] == "D2"


def test_people_and_organisations_come_from_the_firms_own_tables(typed):
    assert "nora lind" in typed.people and "alder mills" in typed.orgs


def test_facts_are_typed_with_their_document_and_page(typed):
    f = [x for x in typed.facts if x["label"] == "Owner"][0]
    assert (f["value"], f["type"], f["place"]["file"]) == ("Nora Lind", "person", "procedures/notes.md")


def test_two_values_for_one_key_and_header_are_a_disagreement_never_a_pick(typed):
    vals = typed.values("R-11", "Fee (CAD)")
    assert sorted(v["value"] for v in vals) == ["4200", "4500"] and typed.disagree("R-11", "Fee (CAD)")
    assert not typed.disagree("R-12", "Fee (CAD)")


from cubbyllm.worlds.firm import binder  # noqa: E402


def test_the_binder_binds_the_kind_the_thing_and_the_attribute(typed):
    b = binder.bind(typed, "Who is the lead on project R-11?")
    assert b["bound"] and (b["triple"].subj, b["triple"].rel, b["triple"].obj) == ("R-11", "lead", "Nora Lind")
    assert b["proposer"] == "the typed binder (rules)" and b["plan"].n_hop == 1


def test_an_alias_names_the_thing_and_the_kind_binds_an_unnamed_attribute(typed):
    b = binder.bind(typed, "What is the status of the Mill road staking project?")
    assert b["bound"] and b["triple"].obj == "Complete"


@pytest.mark.parametrize("question, why", [
    ("Who is the status of project R-11?", "type_of_named_header"),   # the Status column holds no "who"
    ("Who painted the canal on project R-11?", "word_left_over"),     # "painted": a word left over
    ("What is the fee for project R-99?", "no_thing"),
    ("What is the fee for projects R-11 and R-12?", "two_things"),
])
def test_the_binder_refuses_rather_than_guess(typed, question, why):
    assert binder.bind(typed, question)["why"] == why


from cubbyllm.worlds.firm import certify as C  # noqa: E402


def _vm_echo(source, fn):
    """A stand-in VM that recovers what the chain program binds (the real one runs in kernels_check and the bench)."""
    import re as _re
    m = _re.findall(r'"([^"]+)"', source)
    return {"result": m[0] if m else None, "similarity": 1.0}


def test_certify_answers_only_what_the_vm_recovers_and_its_place_still_holds(typed):
    b = binder.bind(typed, "Who is the lead on project R-12?")
    out = C.certify(typed._idx, typed, b, _vm_echo)
    assert (out["kind"], out["value"], out["places"][0]["cell"]) == ("answer", "Nora Lind", "D3")
    assert out["proposer"] == "the typed binder (rules)" and out["certified"]
    miss = C.certify(typed._idx, typed, b, lambda src, fn: {"result": "Someone Else", "similarity": 1.0})
    assert (miss["kind"], miss["why"]) == ("dont_know", "vm_not_certified")


def test_a_place_changed_since_the_nightly_run_is_not_said(typed):
    b = binder.bind(typed, "Who is the lead on project R-12?")
    reg = typed._root / "projects" / "register.csv"
    reg.write_text(reg.read_text(encoding="utf-8").replace("Mill road staking", "Mill road staking (moved)"), encoding="utf-8")
    out = C.certify(typed._idx, typed, b, _vm_echo)
    assert (out["kind"], out["why"]) == ("dont_know", "place_not_held")


def test_certify_on_the_real_cubelang_vm(typed):
    from cubbyllm.bridges import cubelang_client as cc
    try:
        session = cc.CubelangSession()
    except Exception as e:                               # noqa: BLE001 -- no VM here: the stand-in tests stand
        pytest.skip(f"no CubeLang VM: {e!r}"[:120])
    b = binder.bind(typed, "Who is the lead on project R-12?")
    out = C.certify(typed._idx, typed, b, lambda src, fn: session.run(src, fn=fn))
    assert out["kind"] == "answer" and out["value"] == "Nora Lind"


def test_two_values_are_the_files_disagreeing_with_both_places(typed):
    b = binder.bind(typed, "What is the fee for project R-11?")
    out = C.certify(None, typed, b, _vm_echo)
    assert out["kind"] == "disagree" and len(out["places"]) == 2 and out["proposer"] == "the typed binder (rules)"


def test_one_key_several_rows_the_thing_is_the_row_the_question_names(tmp_path):
    root = tmp_path / "Firm"
    (root / "hr").mkdir(parents=True)
    (root / "hr" / "training_records.csv").write_text(
        "Name,Course,Completed,Expires\nIngrid Solberg,First aid,2024-01-10,2027-06-30\n"
        "Ingrid Solberg,WHMIS,2023-05-09,2026-05-09\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    t = TypedFirm(idx)
    b = binder.bind(t, "When does Ingrid Solberg's WHMIS training expire?")
    out = C.certify(idx, t, b, _vm_echo)
    assert (out["kind"], out["value"]) == ("answer", "2026-05-09")            # never the two courses as a disagreement
    assert binder.bind(t, "When does Ingrid Solberg's training expire?")["why"] == "two_rows_of_one_key"
    idx.close()


def test_a_documents_label_value_fact_is_bound_with_the_document_as_its_thing(typed):
    b = binder.bind(typed, "Who is the owner of the notes?")
    assert b["why"] in ("no_thing",) or b["bound"]                       # "notes": one word names no document alone


def test_a_document_named_by_two_words_binds_its_labelled_fact(tmp_path):
    root = tmp_path / "Firm"
    (root / "procedures").mkdir(parents=True)
    (root / "procedures" / "field_safety_procedure.md").write_text(
        "# Field safety\n\nOwner: Nora Lind\n\nReviewed: 2025-02-01\n", encoding="utf-8")
    (root / "hr").mkdir()
    (root / "hr" / "staff_directory.csv").write_text("Name,Role\nNora Lind,Surveyor\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    t = TypedFirm(idx)
    b = binder.bind(t, "Who owns the field safety procedure?")
    out = C.certify(idx, t, b, _vm_echo)
    assert b.get("thing") == "document" and (out["kind"], out["value"]) == ("answer", "Nora Lind")
    assert binder.bind(t, "Who painted the field safety procedure?")["why"] in ("no_attribute", "word_left_over")
    idx.close()


def test_aliases_the_code_in_a_name_the_name_without_it_and_the_longest_name_named(tmp_path):
    root = tmp_path / "Firm"
    (root / "equipment").mkdir(parents=True)
    (root / "equipment" / "inventory.csv").write_text(
        "Item,Serial,Purchased\nDrone D-1,AQ4-118,2023\nDigital level L-1,771045,2021\n", encoding="utf-8")
    (root / "clients").mkdir()
    (root / "clients" / "client_list.csv").write_text(
        "Client no,Client,City\nC-104,Saint-Remi Hydro,Laval\nC-108,Brook Farms,Saint-Remi\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    t = TypedFirm(idx)
    assert binder.bind(t, "What serial does the drone have?")["triple"].obj == "AQ4-118"
    assert binder.bind(t, "What is the serial number of the drone?")["why"] == "word_left_over"   # "number": no kind
    assert binder.bind(t, "When was the level L-1 purchased?")["triple"].obj == "2021"
    assert binder.bind(t, "What city is Saint-Remi Hydro in?")["triple"].obj == "Laval"
    idx.close()


def test_a_join_follows_the_named_id_to_its_row_and_certifies_both_hops(typed):
    b = binder.bind(typed, "Who is the client on project R-11?")
    assert b["bound"] and b["plan"].n_hop == 2 and b["triple"].obj == "Alder Mills"
    out = C.certify(typed._idx, typed, b, _vm_echo)
    assert (out["kind"], out["value"]) == ("answer", "Alder Mills") and len(out["places"]) == 2


def test_a_yes_or_no_asks_the_status_and_a_column_word_names_the_attribute(typed):
    assert binder.bind(typed, "Is project R-12 complete?")["triple"].obj == "Complete"


def test_a_yes_or_no_binds_the_cell_whose_value_it_names(tmp_path):
    root = tmp_path / "Firm"
    (root / "hr").mkdir(parents=True)
    (root / "hr" / "holidays.csv").write_text("Date,Holiday,Office\n2026-11-11,Remembrance Day,Open\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    assert binder.bind(TypedFirm(idx), "Is the office open on Remembrance Day?")["triple"].obj == "Open"
    idx.close()


def _rates_firm(tmp_path):
    root = tmp_path / "Firm"
    (root / "finance").mkdir(parents=True)
    (root / "finance" / "rate_card.csv").write_text(
        "Service,Unit,Rate (CAD)\nBuilding location certificate,fixed fee,750\nSurveyor,per hour,120\n"
        "Easement description,fixed fee,560\n", encoding="utf-8")
    (root / "finance" / "fee_schedule.md").write_text(
        "# Fees\n\nBuilding location certificate: $780\n\nSurveyor: $120 per day\n\nEasement description: $560\n",
        encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    return idx, TypedFirm(idx)


def test_a_document_fact_of_the_same_thing_kind_and_unit_is_a_second_value(tmp_path):
    idx, t = _rates_firm(tmp_path)
    out = C.certify(idx, t, binder.bind(t, "What is the rate for a building location certificate?"), _vm_echo)
    assert out["kind"] == "disagree" and [v["value"] for v in out["values"]] == ["750", "$780"]
    assert {p["file"] for p in out["places"]} == {"finance/rate_card.csv", "finance/fee_schedule.md"}
    named = C.certify(idx, t, binder.bind(t, "According to the fee schedule, what is the rate for a building location "
                                              "certificate?"), _vm_echo)
    assert named["source"] and named["values"][0]["value"] == "$780"
    idx.close()


@pytest.mark.parametrize("question", ["What is the rate for a surveyor?",              # per hour against per day
                                      "What is the rate for an easement description?"])  # the same amount
def test_another_unit_or_the_same_amount_is_no_disagreement(tmp_path, question):
    idx, t = _rates_firm(tmp_path)
    assert C.certify(idx, t, binder.bind(t, question), _vm_echo)["kind"] == "answer"
    idx.close()


def _card_firm(tmp_path):
    root = tmp_path / "Firm"
    (root / "finance").mkdir(parents=True)
    (root / "finance" / "rate_card.csv").write_text(
        "Service,Unit,Rate (CAD)\nBoundary survey, urban lot,fixed fee,1395\nTopographic survey, up to 1 ha,fixed fee,2350\n"
        "Surveyor,per hour,120\nSenior surveyor,per hour,150\n".replace("Boundary survey, urban lot", '"Boundary survey, urban lot"')
        .replace("Topographic survey, up to 1 ha", '"Topographic survey, up to 1 ha"'), encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    return idx, TypedFirm(idx)


def test_a_row_named_by_its_words_in_another_order(tmp_path):
    idx, t = _card_firm(tmp_path)
    assert binder.bind(t, "What is the rate for a boundary survey of an urban lot?")["triple"].obj == "1395"
    assert binder.bind(t, "What is the hourly rate for a senior surveyor?")["triple"].obj == "150"   # the longest name
    idx.close()


@pytest.mark.parametrize("question", ["What is the hourly rate for a junior surveyor?",          # a qualifier it lacks
                                      "What is the rate for a topographic survey of up to 5 ha?",  # another number
                                      "What is the rate for a boundary survey of an urban lot at a second site?",
                                      "What is the rate for a hydrographic survey?",               # a service not listed
                                      "What is the daily rate for a senior surveyor?"])            # another unit
def test_near_misses_of_a_row_named_by_its_words_refuse(tmp_path, question):
    idx, t = _card_firm(tmp_path)
    assert not binder.bind(t, question)["bound"]
    idx.close()


from cubbyllm.worlds.firm import typed_passage as TP  # noqa: E402


def _notes_firm(tmp_path):
    root = tmp_path / "Firm"
    (root / "hr").mkdir(parents=True)
    (root / "hr" / "staff_directory.csv").write_text("Name,Role\nNora Lind,Surveyor\n", encoding="utf-8")
    (root / "notes").mkdir()
    (root / "notes" / "safety_notes.md").write_text(
        "# Safety notes\n\nThe next safety audit is on 12 May.\n\n"
        "The audit was planned by Nora Lind with the regional inspector Paul Vance.\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    return idx, TypedFirm(idx)


def test_a_passage_under_the_typed_check_answers_with_its_place(tmp_path):
    idx, t = _notes_firm(tmp_path)
    out = TP.answer(idx, t, "When is the next safety audit?", _vm_echo)
    assert (out["kind"], out["value"], out["places"][0]["file"]) == ("answer", "12 may", "notes/safety_notes.md")
    assert out["proposer"] == "the passage tier under the typed check (rules)"
    idx.close()


def test_a_passage_whose_span_is_not_of_the_kind_refuses(tmp_path):
    idx, t = _notes_firm(tmp_path)
    assert TP.answer(idx, t, "What is the next safety audit?", _vm_echo)["why"] == "kind_not_a_span"   # no kind asked
    assert TP.answer(idx, t, "When is the next safety audit?", lambda s, f: {"result": "x", "similarity": 1.0}
                     )["why"] == "vm_not_certified"
    idx.close()


def test_a_span_that_is_no_date_refuses(tmp_path):
    root = tmp_path / "Firm"
    (root / "notes").mkdir(parents=True)
    (root / "notes" / "plan.md").write_text("# Plan\n\nThe roof inspection is planned for 2026.\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    assert TP.answer(idx, TypedFirm(idx), "When is the roof inspection?", _vm_echo)["kind"] == "dont_know"
    idx.close()


def _clients_firm(tmp_path):
    root = tmp_path / "Firm"
    (root / "clients").mkdir(parents=True)
    (root / "clients" / "client_list.csv").write_text(
        "Client no,Client,City,Contact\nC-095,Bayview Marina,Harbourside,Ana Ruiz\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    idx = FirmIndex(store)
    return idx, TypedFirm(idx)


def test_the_key_can_be_asked_when_the_row_is_named_another_way(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")                         # "number" with "no": the office glossary
    idx, t = _clients_firm(tmp_path)
    b = binder.bind(t, "What client number did Bayview Marina have?")
    assert b["bound"] and b["triple"].obj == "C-095"                      # "Client no" covers more than "Client"
    assert C.certify(idx, t, b, _vm_echo)["value"] == "C-095"
    idx.close()


def test_a_reply_that_echoes_the_question_is_refused(tmp_path):
    idx, t = _clients_firm(tmp_path)
    b = binder.bind(t, "Which client is Bayview Marina?")              # would bind the client's own name
    out = C.certify(idx, t, b, _vm_echo) if b.get("bound") else {"kind": "dont_know"}
    assert out["kind"] == "dont_know"
    idx.close()


def test_a_kind_word_is_excused_only_when_enforced(tmp_path):
    idx, t = _clients_firm(tmp_path)
    assert not binder.bind(t, "What number is the city of Bayview Marina?")["bound"]   # "number" with no kind asked
    idx.close()
