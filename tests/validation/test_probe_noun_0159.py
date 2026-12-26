"""The noun probe after 0159 reads with the served preset and no flag on, the time check's reads kept."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import probe_noun_0159 as P  # noqa: E402


def test_the_read_runs_with_no_flag_on(tmp_path, monkeypatch):
    import bench_fr_0159 as R
    import bench_loop_wrongs_0150 as B
    for f in ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION"):
        monkeypatch.setenv(f, "1")
    seen = {}
    monkeypatch.setattr(R, "record_time_reads", lambda: seen.setdefault("wrapped", True))
    monkeypatch.setattr(B, "run", lambda s, o, row: seen.update(flags={f: os.environ.get(f) for f in
                        ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")}, row=row))
    monkeypatch.setattr(B, "SET_SHA", None)
    s = tmp_path / "set.jsonl"
    s.write_text('{"id": "a"}\n', encoding="utf-8")
    P.read(str(s), str(tmp_path / "out.jsonl"))
    assert seen == {"wrapped": True, "flags": dict.fromkeys(("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")),
                    "row": "served"}
    assert len(B.SET_SHA) == 64
