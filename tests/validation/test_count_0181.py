"""Order 0181's item 0 tool: each wording is told by its own text, and each refusal is put where its record says."""
from validation import count_0181 as C


def test_each_of_the_seven_wordings_is_told_by_its_text_and_others_are_not_counted():
    said = {
        "fr_dob_etait": "Quelle était la date de naissance de Jessica Tandy ?",
        "fr_dob_est": "Quelle est la date de naissance d'Ernesto Cardenal ?",
        "fr_dod_etait": "Quelle était la date de décès de Walter Burkert ?",
        "fr_dod_est": "Quelle est la date de décès de Walter Burkert ?",
        "fr_quand_decede": "Quand est décédée Mary Watson Whitney ?",
        "fr_dob_donnes": "Quelle date de naissance donnes-tu pour Greta Gerwig ?",
        "en_dob_know": "Do you know Blanche Sweet's date of birth?",
    }
    assert {C.wording(t) for t in said.values()} == set(said) and all(C.wording(t) == k for k, t in said.items())
    for other in ("En quelle année est né Denis Julien ?", "What is Adam Gnade's birthday?",
                  "Quand est mort Victor Hugo ?", "Où est-ce que Frank Pantridge est né ?"):
        assert C.wording(other) is None


def test_where_reads_the_record_and_never_calls_a_refusal_an_answer():
    assert C.where({"answer": "1907-04-07", "verified": True}) == "answered"
    assert C.where({"answer": "1907", "verified": False, "reason": "no_plan"}) == "plan"
    assert C.where({"reason": "plan_wants_a_number_not_in_the_question"}) == "plan"
    assert C.where({"reason": "plan_does_not_cover_question",
                    "refused": {"unknown_relations": ["you"], "tail_relation": None}}) == "parse"
    assert C.where({"reason": "plan_does_not_cover_question",
                    "refused": {"unknown_relations": [], "tail_relation": "birth date"}}) == "relation"
    assert C.where({"reason": "retrieval_exhausted"}) == "walk"
    assert C.where({"reason": "ambiguous_hop"}) == "walk"


def test_the_count_reads_this_trees_probe_and_skips_a_source_it_cannot_find(monkeypatch, tmp_path):
    (tmp_path / "a.jsonl").write_text(
        '{"id": "x", "text": "Quand est décédé Ernesto Cardenal ?", "rec": {"reason": "no_plan"}}\n'
        '{"id": "y", "text": "Quand est mort Victor Hugo ?", "rec": {"reason": "no_plan"}}\n', encoding="utf-8")
    monkeypatch.setattr(C, "ROOT", tmp_path)
    monkeypatch.setattr(C, "SOURCES", [("0168", "plain", None, "a.jsonl"), ("0168", "stage", None, "missing.jsonl")])
    got = C.count()
    assert got["by wording and arm"] == {"fr_quand_decede": {"0168 plain": {"no_plan": 1}}}
    assert [s["path"] for s in got["sources"]] == ["a.jsonl"] and len(got["rows"]) == 1
    assert "fr_dob_est" in got["wordings in no read"]
