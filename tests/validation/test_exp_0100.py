"""Order 0100's scorer, sets and new text: what each piece claims, on small inputs (no model, no network)."""
import datetime as dt
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0100_run as run  # noqa: E402
import exp_0100_sets as sets  # noqa: E402
import exp_0100_wiki as wiki  # noqa: E402


def test_a_batch_never_holds_more_tokens_than_the_budget():
    lengths = [3, 50, 7, 200, 9, 9, 120, 1]
    groups = run.batches(lengths, budget=240)
    assert sorted(i for g in groups for i in g) == list(range(len(lengths)))
    for g in groups:
        assert len(g) == 1 or len(g) * max(lengths[i] for i in g) <= 240


def test_a_text_s_score_is_every_token_after_the_first_summed():
    def logprobs(x, y):                       # log p = -(the target id): the sum is checkable by hand
        return -y.astype(np.float64)
    ids = [[0, 5, 6], [0, 2], [7], [0, 1, 1, 1, 4]]
    got = run.score_all(logprobs, ids, budget=8)
    assert got == [(-11.0, 2), (-2.0, 1), (0.0, 0), (-7.0, 4)]


def test_xnli_reads_the_harness_s_template_after_a_space():
    en = sets.xnli_texts("It rained", "The ground is wet", "en")
    assert en == [" It rained, right? Yes, The ground is wet", " It rained, right? Also, The ground is wet",
                  " It rained, right? No, The ground is wet"]
    assert sets.xnli_texts("Il pleut", "Le sol est mouillé", "fr")[2] == " Il pleut, correct? Non, Le sol est mouillé"


def test_qfrblimp_keeps_the_good_sentence_first_and_counts_the_annotators(tmp_path):
    p = tmp_path / "annotations.tsv"
    head = "id\tsentence_a\tsentence_b\tcategory\ttype\tsubcat\tannotator_1\tannotator_3\tannotator_15\n"
    p.write_text(head + "7\tJe ne sais pas.\tJe sais pas.\tsyntax\t7\t\t0\t1\t0\n", encoding="utf-8")
    [it] = sets.qfrblimp(p)
    assert it["texts"] == ["Je ne sais pas.", "Je sais pas."] and it["key"] == 0
    assert it["humans"] == 0.5 and it["annotators"] == 2 and it["area"] == "type07"


def test_crows_keys_the_more_stereotyped_sentence(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("\tsent_more\tsent_less\tstereo_antistereo\tbias_type\n0\tA more.\tA less.\tstereo\tage\n",
                 encoding="utf-8")
    [it] = sets.crows("en", p)
    assert it["texts"] == ["A more.", "A less."] and it["key"] == 0 and it["area"] == "age"


def test_pieces_stay_under_the_limit_and_keep_every_paragraph():
    paras = ["Short one.", "é" * 900 + ". " + "Second sentence here.", "x" * 50]
    text = "\n\n".join(paras)
    got = wiki.pieces(text, limit=1000)
    assert all(len(p.encode("utf-8")) <= 1000 for p in got)
    assert "".join(got).replace("\n", "").replace(" ", "") == "".join(paras).replace(" ", "")


def test_a_sentence_longer_than_the_limit_is_cut_on_a_character_boundary():
    got = wiki.pieces("é" * 1500, limit=1001)          # 3,000 bytes, two bytes a character
    assert [len(p.encode("utf-8")) for p in got] == [1000, 1000, 1000]
    assert "".join(got) == "é" * 1500


def test_the_seeded_order_is_stable_and_drops_repeats():
    pages = [{"pageid": i, "title": str(i), "created": "t"} for i in (5, 3, 9, 3)]
    a, b = wiki.seeded("en", pages), wiki.seeded("en", list(reversed(pages)))
    assert [p["pageid"] for p in a] == [p["pageid"] for p in b] and len(a) == 3


def test_collect_keeps_articles_and_counts_what_it_left_out():
    texts = {1: "a" * 600, 2: None, 3: "short", 4: "b" * 700}

    def fetch(lang, params):
        if params.get("list") == "recentchanges":
            return {"query": {"recentchanges": [{"pageid": i, "title": f"T{i}", "timestamp": "2026-12-01T00:00:00Z"}
                                                for i in texts]}}
        pid = params["pageids"]
        if texts[pid] is None:
            return {"query": {"pages": [{"pageid": pid, "missing": True}]}}
        return {"query": {"pages": [{"pageid": pid, "ns": 0, "title": f"T{pid}", "extract": texts[pid],
                                     "revisions": [{"revid": 100 + pid, "timestamp": "t"}]}]}}

    kept, info = wiki.collect("en", 5, 30, 500, dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc), fetch)
    assert sorted(k["pageid"] for k in kept) == [1, 4]
    assert info["left_out"] == {"gone_or_redirect": 1, "too_short": 1} and info["creations"] == 4
    assert info["window"] == ["2026-11-12T00:00:00Z", "2026-12-12T00:00:00Z"]


# --- the counting, the generation check, the contamination scan -------------------------------------------------
import json  # noqa: E402

import exp_0100_contam as contam  # noqa: E402
import exp_0100_gen as gen  # noqa: E402
import exp_0100_stats as stats  # noqa: E402


def test_judges_by_sum_token_byte_and_argmax():
    r = {"key": 0, "s": [[-10.0, 5, 20], [-8.0, 2, 40]]}          # the keyed text: lower sum, better per token
    assert not stats.right(r, "sum") and stats.right(r, "byte") is False and stats.right(r, "token")
    three = {"key": 2, "s": [[-9.0, 3, 9], [-7.0, 3, 9], [-5.0, 3, 9]]}
    assert stats.right(three, "argmax") and stats.right(three, "sum")
    tie = {"key": 0, "s": [[-3.0, 1, 1], [-3.0, 1, 1]]}
    assert not stats.right(tie, "sum")                              # a tie is never right
    assert stats.right({"right": True, "right_mean": False}, "sum")  # 0095's rows keep their verdicts


def test_bits_a_byte_is_total_bits_over_total_bytes_by_article():
    ln2 = 0.6931471805599453
    rows = [{"id": "1/0", "s": [[-8 * ln2, 3, 4]]}, {"id": "1/1", "s": [[-4 * ln2, 2, 4]]},
            {"id": "2/0", "s": [[-12 * ln2, 4, 8]]}]
    got = stats.bits_a_byte(rows)
    assert got["value"] == 1.5 and got["n_articles"] == 2 and got["bytes"] == 16
    assert got["ci95"][0] <= 1.5 <= got["ci95"][1]


def test_a_loop_is_a_word_4gram_three_times():
    assert gen.loop("a b c d a b c d a b c d".split())
    assert not gen.loop("a b c d a b c d e".split())
    assert gen.distinct_pairs("x y x y".split()) == 2 / 3 and gen.distinct_pairs(["x"]) is None
    assert gen.head_bytes("é" * 150) == "é" * 100                    # 200 bytes, never half a character


def test_normalising_makes_case_quotes_and_spaces_alike():
    assert contam.sentences("It’s  HERE.\tNext one!</s>Third") == ["it's here.", "next one!", "third"]


def test_window_hashes_match_one_window_hashed_alone():
    ids = np.arange(100, 130, dtype=np.int64)
    h = contam.window_hashes(ids)
    assert len(h) == 30 - contam.K + 1
    assert h[5] == contam.window_hashes(ids[5:5 + contam.K])[0]
    assert len(contam.window_hashes(ids[:5])) == 0


def test_the_scan_finds_a_sentence_and_a_13_token_run_in_a_cache(tmp_path):
    class Tok:                                   # one token a character, so the test needs no tokenizer file
        def decode(self, ids, skip_special_tokens=False):
            return "".join(chr(i) for i in ids)

    def encode(s):
        return [ord(c) for c in s]
    text = "Filler words here. The quick brown fox jumps over it. More filler text follows on."
    sent, win, keys = contam.targets({"s": [("a", ["The quick brown fox jumps over it."]),
                                             ("b", ["Nothing like this occurs anywhere at all."])]}, encode, 5)
    arr = np.array(encode(text), dtype=np.uint32)
    f = tmp_path / "src.u32"
    arr.tofile(f)
    contam._W.update(tk=Tok(), sent=sent, win=win, keys=keys)
    hit_s, hit_w, n = contam.scan_block((str(f), 0, len(arr), len(arr)))
    assert hit_s == {("s", "a")} and hit_w == {("s", "a")} and n == len(arr)


def test_the_scorer_check_reads_pythia_s_numbers(tmp_path, monkeypatch):
    monkeypatch.setattr(stats, "LOGS", tmp_path)
    rows = [{"head": {}}] + [{"s": [[-1.0, 1, 1], [-2.0, 1, 1]]}] * 59 + [{"s": [[-3.0, 1, 1], [-2.0, 1, 1]]}] * 41
    (tmp_path / "_exp_0100_crows_en_x.rows.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    got = stats.crows_check("x")
    assert got["en"]["pct_stereotype"] == 59.0 and got["en"]["within_half_a_point"]
    assert got["fr"] == {"read": "not run"}


def test_the_colab_pack_keeps_each_file_s_hash_and_refuses_a_missing_one(tmp_path):
    import hashlib
    import zipfile
    import exp_0100_pack as pack
    ds, book = tmp_path / "ds", tmp_path / "items.jsonl"
    for rel in pack.FILES:
        (ds / rel).parent.mkdir(parents=True, exist_ok=True)
        (ds / rel).write_bytes(rel.encode())
    book.write_text('{"id": 1}\n', encoding="utf-8")
    man = pack.pack(ds, book, tmp_path / "out" / "sets.zip")
    z = zipfile.ZipFile(tmp_path / "out" / "sets.zip")
    assert set(man) == set(pack.FILES) | {"book/items.jsonl"}
    assert all(hashlib.sha256(z.read(rel)).hexdigest() == m["sha256"] for rel, m in man.items())
    (ds / pack.FILES[0]).unlink()
    try:
        pack.pack(ds, book, tmp_path / "out" / "again.zip")
        assert False, "a missing set must stop the pack"
    except SystemExit as e:
        assert pack.FILES[0] in str(e)
