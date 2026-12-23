"""Order 0139 (Cowork 17:22): ask-words by column concept, and the attribute picking the table."""
from cubbyllm.worlds.firm import binder, concepts, nightly
from cubbyllm.worlds.firm.index import FirmIndex
from cubbyllm.worlds.firm.typed import TypedFirm


def _firm(tmp_path):
    root = tmp_path / "Firm"
    (root / "hr").mkdir(parents=True)
    (root / "hr" / "staff_directory.csv").write_text(
        "Name,Job title,Start date,Phone,Email\nAna Ruiz,Field technician,2021-04-12,555-0101,ana@example.test\n",
        encoding="utf-8")
    (root / "hr" / "trainings.csv").write_text(
        "Name,Course,Completed\nAna Ruiz,First aid,2024-02-01\nAna Ruiz,Confined spaces,2024-06-03\n", encoding="utf-8")
    store = tmp_path / "s.sqlite"
    nightly.run(root, store, lambda *_: None)
    return TypedFirm(FirmIndex(store))


def test_the_concepts_file_is_read_and_off_by_default(monkeypatch):
    assert "start_date" in concepts.of("Start date") and "phone" in concepts.of("Phone")
    monkeypatch.delenv(concepts.FLAG, raising=False)
    assert concepts.asks_for("Start date") == set()


def test_off_a_rewording_refuses_and_on_it_binds_the_concept(tmp_path, monkeypatch):
    monkeypatch.delenv(concepts.FLAG, raising=False)
    assert not binder.bind(_firm(tmp_path / "off"), "When did Ana Ruiz join?")["bound"]
    monkeypatch.setenv(concepts.FLAG, "1")
    t = _firm(tmp_path / "on")
    assert binder.bind(t, "When did Ana Ruiz join?")["triple"].obj == "2021-04-12"
    assert binder.bind(t, "What position does Ana Ruiz hold?")["why"] == "word_left_over"   # "hold": no concept
    assert binder.bind(t, "What is Ana Ruiz's position?")["triple"].obj == "Field technician"


def test_the_attribute_picks_the_table(tmp_path):
    t = _firm(tmp_path)                                  # two training rows; only the directory has an email
    assert binder.bind(t, "What is Ana Ruiz's email?")["triple"].obj == "ana@example.test"
    assert binder.bind(t, "When did Ana Ruiz complete the course?")["why"] == "two_rows_of_one_key"


def test_an_ask_word_is_never_reached_through_the_glossary(tmp_path, monkeypatch):
    monkeypatch.setenv(concepts.FLAG, "1")
    monkeypatch.setenv("CB_FIRM_GLOSSARY", "1")
    root = tmp_path / "Firm"
    (root / "finance").mkdir(parents=True)
    (root / "finance" / "rate_card.csv").write_text("Role,Rate (CAD)\nPartner,205\n", encoding="utf-8")
    nightly.run(root, tmp_path / "s.sqlite", lambda *_: None)
    t = TypedFirm(FirmIndex(tmp_path / "s.sqlite"))
    assert binder.bind(t, "How much does a partner bill?")["triple"].obj == "205"               # "bill": the word itself
    assert not binder.bind(t, "What amount does an invoice for a partner need?")["bound"]   # "invoice" -> "bill": no


def test_a_word_of_the_row_name_can_be_the_ask_word(tmp_path):
    root = tmp_path / "Firm"
    (root / "finance").mkdir(parents=True)
    (root / "finance" / "charges.csv").write_text("Charge,Fee (CAD),Notes\nLate payment fee,40,after 5 days\n",
                                                   encoding="utf-8")
    nightly.run(root, tmp_path / "s.sqlite", lambda *_: None)
    t = TypedFirm(FirmIndex(tmp_path / "s.sqlite"))
    assert binder.bind(t, "What is the late payment fee?")["triple"].obj == "40"       # "fee": the name, then the column
    assert binder.bind(t, "What are the notes on the late payment fee?")["triple"].obj == "after 5 days"
