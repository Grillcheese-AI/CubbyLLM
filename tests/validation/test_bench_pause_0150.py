"""The 0150 bench (and every read built on it: 0152, 0153, 0154) stops on master's PAUSE-CARD from a worktree: the
main checkout's root is read from the worktree's ``.git`` file, not taken to be ``CUBBY_DATA``."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "validation") not in sys.path:
    sys.path.insert(0, str(ROOT / "validation"))

import bench_loop_wrongs_0150 as B  # noqa: E402


def test_a_worktree_finds_the_main_checkouts_root(tmp_path):
    main, wt = tmp_path / "main", tmp_path / "wt"
    (main / ".git" / "worktrees" / "wt").mkdir(parents=True)
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {main / '.git' / 'worktrees' / 'wt'}\n", encoding="utf-8")
    assert B.main_root(wt) == main and B.main_root(main) == main


def test_no_git_names_no_root(tmp_path):
    assert B.main_root(tmp_path) is None
    (tmp_path / ".git").write_text("not a gitdir line\n", encoding="utf-8")
    assert B.main_root(tmp_path) is None


def test_the_pause_files_include_the_main_root():
    main = B.main_root()
    assert main is not None and main / "PAUSE-CARD" in B.pause_files()
