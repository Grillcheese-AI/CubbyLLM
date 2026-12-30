"""Order 0155's bench: each arm reads with exactly its flags (the others cleared, whatever the shell had), and the
fresh set is refused until its hash is pinned."""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "validation") not in sys.path:
    sys.path.insert(0, str(ROOT / "validation"))

import bench_tier_0155 as T  # noqa: E402

WANT = {"tier": {"CB_STATEMENT_TIME"}, "place": {"CB_PLACE_SUBJECT", "CB_PLACE_RELATION"},
        "stage": {"CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION"}}


@pytest.mark.parametrize("arm", sorted(WANT))
def test_each_arm_reads_with_its_flags_only(arm, tmp_path, monkeypatch):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    for f in T.FLAGS:
        monkeypatch.setenv(f, "1")                       # a shell that had every flag on
    seen = {}

    def run(*_a, **_k):                                  # the read itself is not run: only the flags it would see
        seen["on"] = {f for f in T.FLAGS if T.os.environ.get(f) == "1"}
    monkeypatch.setattr(T.B, "run", run)
    T.main(["--arm", arm, "--set", str(s), "--out", str(tmp_path / "out.jsonl"), "--dev"])
    assert seen["on"] == WANT[arm]                       # monkeypatch restores the shell's flags afterwards


def test_the_fresh_set_is_refused_until_pinned(tmp_path, monkeypatch):
    s = tmp_path / "set.jsonl"
    s.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(T, "SET_SHA_PINNED", "")
    with pytest.raises(SystemExit):
        T.main(["--arm", "stage", "--set", str(s), "--out", str(tmp_path / "out.jsonl")])
