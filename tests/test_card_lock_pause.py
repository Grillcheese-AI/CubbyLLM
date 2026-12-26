"""tests/test_card_lock_pause.py -- PAUSE-CARD is read at the root of master's checkout, from a worktree too.

Found 2026-12-26 (Code A, 0165): the benches read ``ROOT / "PAUSE-CARD"``, their own checkout's root; run from a
clean worktree (as every bench now is), they would never see Nick's file at master's root.
"""
from __future__ import annotations

from cubbyllm.card_lock import pause_path

__wiring__ = "TEST"


def test_a_worktree_reads_masters_pause_card(tmp_path):
    master, wt = tmp_path / "CubbyLLM", tmp_path / "wt_0147"
    (master / ".git" / "worktrees" / "wt_0147").mkdir(parents=True)
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {master / '.git' / 'worktrees' / 'wt_0147'}\n", encoding="utf-8")
    assert pause_path(wt) == master / "PAUSE-CARD"
    (master / "PAUSE-CARD").write_text("")
    assert pause_path(wt).exists() and not (wt / "PAUSE-CARD").exists()


def test_master_and_a_plain_folder_read_their_own_root(tmp_path):
    (tmp_path / "m" / ".git").mkdir(parents=True)
    assert pause_path(tmp_path / "m") == tmp_path / "m" / "PAUSE-CARD"
    assert pause_path(tmp_path) == tmp_path / "PAUSE-CARD"


def test_a_relative_gitdir_and_one_that_is_no_worktree(tmp_path):
    master, wt = tmp_path / "m", tmp_path / "m" / "wts" / "a"
    (master / ".git" / "worktrees" / "a").mkdir(parents=True)
    wt.mkdir(parents=True)
    (wt / ".git").write_text("gitdir: ../../.git/worktrees/a", encoding="utf-8")
    assert pause_path(wt) == (master / "PAUSE-CARD").resolve()
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / ".git").write_text(f"gitdir: {tmp_path / 'elsewhere' / 'modules' / 'x'}", encoding="utf-8")
    assert pause_path(sub) == sub / "PAUSE-CARD"                 # a submodule's .git: its own root
