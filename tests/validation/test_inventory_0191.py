"""Order 0191's inventory and French share, on made folders: counts by split, the side sampled, a held set never
read for a sample, no record's text in the output, the licence line quoted, and the mix's share."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))

import inventory_0191 as inv  # noqa: E402
import lang_share_0191 as ls  # noqa: E402

SECRET = "Zorbulon the quiet heron was never in any set"


class FakeEnc:
    def __init__(self, n):
        self.ids = list(range(n))


class FakeTk:
    """A word a token; `decode_batch` gives back made French or English text by the window's first id."""
    def encode_batch(self, texts):
        return [FakeEnc(len(t.split())) for t in texts]

    def decode_batch(self, seqs, skip_special_tokens=False):
        fr = "La ville a été fondée par les moines et elle est une des plus anciennes du pays."
        en = "The town was built by the monks and it is one of the oldest in the land."
        return [fr if s[0] % 2 else en for s in seqs]


def _folder(tmp_path):
    d = tmp_path / "set"
    (d / ".cache").mkdir(parents=True)
    (d / ".cache" / "x.bin").write_bytes(b"0" * 10)
    rows = [{"split": "train" if i % 4 else "test", "text": f"The record number {i} is one of the rows that we keep."}
            for i in range(40)]
    rows[1]["text"] = SECRET + " and it is the one of the train side."
    with open(d / "rows.jsonl", "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")
    (d / "README.md").write_text("# a set\nlicense: cc-by-4.0\nnothing else\n", encoding="utf-8")
    return d


def _row(state, **kw):
    return dict(name="made", root="$MADE", files=["rows.jsonl"], state=state, of="a test", what="made rows",
                by="split", lic="README.md", read=["text"], where={"split": ["train"]}, **kw)


def test_counts_by_split_and_the_side_sampled(tmp_path):
    d = _folder(tmp_path)
    out = inv.measure(FakeTk(), _row("new"), lambda r: str(d))
    assert out["files"] == 2 and out["aside_files"] == 1 and out["aside_bytes"] == 10
    assert out["counted"] == [{"file": "rows.jsonl", "rows": 40, "by_split": {"test": 10, "train": 30}}]
    assert out["side_rows"] == 30
    assert out["sample"]["records"] == 30                    # every train row of the 40 (K is larger)
    assert out["licence_quoted"] == {"file": "README.md", "lines": ["license: cc-by-4.0"]}
    assert SECRET not in json.dumps(out)                     # counts only: no record's text in the output


def test_a_held_set_is_counted_never_sampled(tmp_path):
    d = _folder(tmp_path)
    for state in ("held or test", "benchmark split", "in already"):
        out = inv.measure(FakeTk(), _row(state), lambda r: str(d))
        assert "sample" not in out and "tokens_est" not in out
        assert out["counted"][0]["rows"] == 40


def test_text_of_reads_the_named_fields_and_lists():
    rec = {"q": "a", "replies": [{"text": "b"}, {"text": "c"}], "n": 3, "m": {"x": "d"}}
    assert inv.text_of(rec, ["q", "replies[].text"]) == "a\nb\nc"
    assert inv.text_of(rec, None) == "a\nb\nc\nd"


def test_the_sample_is_spread_through_the_file(tmp_path):
    d = _folder(tmp_path)
    got = list(inv.sample(str(d / "rows.jsonl"), 40, None, k=4))
    assert [int(r["text"].split()[3]) for r in got if r["text"].split()[3].isdigit()] == [5, 15, 25, 35]


def test_shard_langs_reads_the_train_side_only(tmp_path):
    p = tmp_path / "s.u32"
    a = np.zeros(10_000, dtype=np.uint32)
    a[:5_000] = 1                                             # odd ids: French windows, then English
    a.tofile(p)
    all_side = ls.shard_langs(FakeTk(), str(p), hold=0, n=64, w=16)
    train_fr = ls.shard_langs(FakeTk(), str(p), hold=5_000, n=64, w=16)
    assert train_fr["train_tokens"] == 5_000 and train_fr["langs"]["fr"] == 1.0
    assert 0.2 < all_side["langs"]["fr"] < 0.8


def test_the_mix_share_weights_each_source_and_lists_the_rest():
    src = [{"name": "a", "b": {"share": 0.6}}, {"name": "b", "b": {"share": 0.3}}, {"name": "c", "b": {"share": 0.1}}]
    m = ls.mix_share(src, {"a": {"en": 1.0, "fr": 0.0, "other": 0.0}, "b": {"en": 0.5, "fr": 0.5, "other": 0.0}})
    assert m["measured_share"] == 0.9 and m["fr"] == 0.15 and m["unmeasured"] == {"c": 0.1}
    assert m["fr_of_measured"] == round(0.15 / 0.9, 4)


def test_the_proposal_refuses_a_held_file_by_name_and_by_hash(tmp_path):
    import mix2_0191 as m2
    d = tmp_path / "src"
    d.mkdir()
    (d / "train.jsonl").write_text('{"a": 1}\n', encoding="utf-8")
    (d / "test.jsonl").write_text('{"a": 2}\n', encoding="utf-8")
    (d / "copy.jsonl").write_text('{"a": 2}\n', encoding="utf-8")          # the test file under another name
    held = {m2.sha256(str(d / "test.jsonl"))}
    kept = [{"order": "0001", "what": "src's held side", "state": "held"}]
    assert m2.check("src", str(d), ["train.jsonl"], kept, held)["ok"]
    by_name = m2.check("src", str(d), ["test.jsonl"], kept, set())
    assert not by_name["ok"] and by_name["held_names"] == ["test.jsonl"]
    by_hash = m2.check("src", str(d), ["copy.jsonl"], kept, held)
    assert not by_hash["ok"] and by_hash["held_hashes"] == ["copy.jsonl"]
    assert by_hash["kept_out_naming_it"] == ["0001"]


def test_a_new_source_takes_its_samples_languages_or_its_peoples_side():
    sampled = {"sample": {"langs": {"en": 0.2, "fr": 0.8, "other": 0.0}}}
    turns = {"measured": {"files": [{"sample": {"user": {"langs": {"en": 1.0, "fr": 0.0, "other": 0.0}},
                                                "assistant": {"langs": {"en": 0.0, "fr": 1.0, "other": 0.0}}}}]}}
    assert ls.new_langs(sampled)["fr"] == 0.8
    assert ls.new_langs(turns)["en"] == 1.0
    assert ls.new_langs({"measured": {"files": [{"rows": 3}]}}) is None


def test_a_row_without_a_card_says_where_it_looked_and_a_counts_only_set_is_never_read(tmp_path):
    d = tmp_path / "set"
    d.mkdir()
    (d / "rows.jsonl").write_text('{"text": "license: cc-by-4.0"}\n', encoding="utf-8")   # data, not a card
    none = inv.licence_of({"root": "$MADE", "of": "0001", "cls": "own"}, str(d))
    assert "none_found" in none and "$MADE" in none["none_found"] and none["note"].startswith("ours: ")
    (d / "README.md").write_text("license: cc-by-4.0\n", encoding="utf-8")
    found = inv.licence_of({"root": "$MADE"}, str(d))
    assert found == {"files": ["README.md"], "lines": ["license: cc-by-4.0"]}
    sealed = inv.licence_of({"root": "$MADE", "special": "counts_only", "lic_note": "theirs"}, str(d))
    assert "none_quoted" in sealed and "lines" not in sealed and sealed["note"] == "theirs"


def test_a_list_is_read_by_its_items_role():
    rec = {"conversation_a": [{"role": "user", "content": "q1"}, {"role": "assistant", "content": "a1"},
                              {"role": "user", "content": "q2"}]}
    assert inv.text_of(rec, ["conversation_a[role=user].content"]) == "q1\nq2"
    assert inv.text_of(rec, ["conversation_a[].content"]) == "q1\na1\nq2"


def test_a_flat_chat_is_read_by_its_speakers_turns_only():
    rec = {"text": "user: hello there\nShikikan: a name inside the turn\nassistant: hi\nuser: bye"}
    assert inv.text_of(rec, ["text@user"]) == "hello there\nShikikan: a name inside the turn\nbye"


def test_a_history_book_is_matched_by_its_name_or_within_one():
    import history_dups_0191 as hd
    books = {hd.norm("The_Great War, Vol. 1.txt"), hd.norm("facts-on-file world history 1900.pdf")}
    names = {hd.norm("the great war vol 1.epub"), hd.norm("World History 1900"), hd.norm("Unknown book"),
             hd.norm("war great")}
    got = hd.matches(names, books)
    assert got == {"names": 4, "exact": 1, "within": 1, "neither": 2}     # two words is too few for "within"
